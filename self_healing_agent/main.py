from __future__ import annotations

from pathlib import Path

from agent.log_parser import extract_error_context
from agent.repair_agent import generate_patch
from agent.triage_agent import triage_failure
from sandbox.evaluator import evaluate_patch


def main() -> None:
    project_root = Path(__file__).resolve().parent

    log_path = project_root / "sandbox" / "dummy_failed_log.txt"
    source_path = project_root.parent / "cicd-benchmark" / "src" / "calculator.py"

    extracted_log = extract_error_context(str(log_path))

    category = triage_failure(extracted_log)
    print(category)
    if category != "SOURCE_CODE_BUG":
        return

    broken_code = source_path.read_text(encoding="utf-8")

    patch_output = generate_patch(extracted_log, broken_code)
    print(patch_output["thought_process"])

    fixed_code = patch_output["fixed_code"]

    evaluation_result = evaluate_patch("../cicd-benchmark", "src/calculator.py", fixed_code)
    print(evaluation_result)


if __name__ == "__main__":
    main()