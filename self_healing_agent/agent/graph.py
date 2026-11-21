from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, StateGraph

from .log_parser import extract_error_context
from .rag import retrieve_context
from .repair_agent import generate_patch
from .triage_agent import triage_failure
from ..github.pr_generator import create_local_commit
from ..sandbox.evaluator import evaluate_patch


class AgentState(TypedDict):
    repo_path: str
    file_path: str
    log_content: str
    category: str
    fixed_code: str
    retrieved_code: str
    sandbox_success: bool
    attempts: int
    branch_name: str


def node_triage(state: AgentState) -> dict:
    result = triage_failure(state["log_content"])
    return {"category": result}


def node_retrieve(state: AgentState) -> dict:
    result = retrieve_context(state["log_content"])
    return {
        "file_path": result["file_path"],
        "retrieved_code": result["code_content"],
    }


def node_repair(state: AgentState) -> dict:
    current_log = state["log_content"]
    if state["attempts"] > 0:
        current_log = current_log + "\nPrevious fix failed. Try again."

    result = generate_patch(current_log, state["retrieved_code"])
    return {
        "fixed_code": result["fixed_code"],
        "log_content": current_log,
        "attempts": state["attempts"] + 1,
    }


def node_verify(state: AgentState) -> dict:
    result = evaluate_patch(state["repo_path"], state["file_path"], state["fixed_code"])
    updated_log = state["log_content"]

    if not result["success"]:
        failure_output = "\n".join(
            part for part in [result.get("pytest_stdout", ""), result.get("pytest_stderr", "")] if part
        )
        if failure_output:
            updated_log = updated_log + "\n" + failure_output

    return {"sandbox_success": result["success"], "log_content": updated_log}


def node_pr(state: AgentState) -> dict:
    result = create_local_commit(state["repo_path"], state["file_path"], state["fixed_code"])
    return {"branch_name": result}


def route_after_triage(state: AgentState):
    cat = state.get("category", "")
    if cat in ["SOURCE_CODE_BUG", "ENVIRONMENT_CONFIG"]:
        return "retrieve"
    return END


def route_after_verify(state: AgentState):
    if state["sandbox_success"] is True:
        return "pr"
    elif state["attempts"] < 3:
        return "repair"
    else:
        return END


workflow = StateGraph(AgentState)
workflow.add_node("triage", node_triage)
workflow.add_node("retrieve", node_retrieve)
workflow.add_node("repair", node_repair)
workflow.add_node("verify", node_verify)
workflow.add_node("pr", node_pr)

workflow.set_entry_point("triage")
workflow.add_conditional_edges("triage", route_after_triage)
workflow.add_edge("retrieve", "repair")
workflow.add_edge("repair", "verify")
workflow.add_conditional_edges("verify", route_after_verify)
workflow.add_edge("pr", END)

graph_app = workflow.compile()
app = graph_app


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    log_path = project_root / "sandbox" / "dummy_failed_log.txt"

    initial_state: AgentState = {
        "repo_path": "../cicd-benchmark",
        "log_content": extract_error_context(str(log_path)),
        "category": "",
        "fixed_code": "",
        "retrieved_code": "",
        "sandbox_success": False,
        "attempts": 0,
        "branch_name": "",
    }

    final_state = graph_app.invoke(initial_state)
    print(final_state)
