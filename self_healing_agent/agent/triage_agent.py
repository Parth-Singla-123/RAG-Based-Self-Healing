from __future__ import annotations

from pathlib import Path

from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq


llm = ChatGroq(
    model_name="openai/gpt-oss-120b",
    temperature=0
)


def triage_failure(extracted_log: str) -> str:
    prompt = PromptTemplate.from_template(
        "You are a CI/CD triage agent. Read the following error log. Categorize the failure into one of these categories: [SOURCE_CODE_BUG, ENVIRONMENT_CONFIG, DEPENDENCY_ERROR, FLAKY_TEST, UNKNOWN]. Return ONLY the category name and nothing else. Log: {log}"
    )
    chain = prompt | llm
    result = chain.invoke({"log": extracted_log})
    return result.content


if __name__ == "__main__":
    from log_parser import extract_error_context

    log_path = Path(__file__).resolve().parent.parent / "sandbox" / "dummy_failed_log.txt"
    extracted_log = extract_error_context(str(log_path))
    category = triage_failure(extracted_log)
    print(category)