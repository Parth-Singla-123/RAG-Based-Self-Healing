from __future__ import annotations

from pathlib import Path
from subprocess import CompletedProcess, run
from textwrap import dedent
from typing import Any


def _resolve_repo_path(source_repo_path: str) -> Path:
    candidate_paths = [
        Path(source_repo_path),
        Path(__file__).resolve().parent / source_repo_path,
        Path(__file__).resolve().parent.parent / source_repo_path,
        Path(__file__).resolve().parent.parent.parent / source_repo_path,
    ]

    for candidate in candidate_paths:
        if candidate.exists():
            return candidate.resolve()

    return Path(source_repo_path).resolve()


def _run_pytest(repo_path: Path) -> CompletedProcess[str]:
    return run(
        ["pytest", "-q"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=False,
    )


def evaluate_patch(source_repo_path: str, file_to_modify: str, new_file_content: str) -> dict:
    repo_path = _resolve_repo_path(source_repo_path)
    target_file = repo_path / file_to_modify

    target_file.parent.mkdir(parents=True, exist_ok=True)
    
    # --- NEW: MARKDOWN SANITIZER ---
    cleaned_code = new_file_content.strip()
    if cleaned_code.startswith("```python"):
        cleaned_code = cleaned_code[9:]
    elif cleaned_code.startswith("```"):
        cleaned_code = cleaned_code[3:]
        
    if cleaned_code.endswith("```"):
        cleaned_code = cleaned_code[:-3]
        
    cleaned_code = cleaned_code.strip()
    # -------------------------------

    target_file.write_text(cleaned_code, encoding="utf-8")

    pytest_result = _run_pytest(repo_path)

    return {
        "success": pytest_result.returncode == 0,
        "source_repo_path": str(repo_path),
        "file_to_modify": str(target_file),
        "pytest_returncode": pytest_result.returncode,
        "pytest_stdout": pytest_result.stdout,
        "pytest_stderr": pytest_result.stderr,
    }


if __name__ == "__main__":
    fixed_calculator_code = dedent(
        '''
        class Calculator:
            def add(self, a, b):
                return a + b

            def subtract(self, a, b):
                return a - b

            def multiply(self, a, b):
                return a * b

            def divide(self, a, b):
                return a / b
        '''
    ).strip() + "\n"

    result = evaluate_patch(
        "../cicd-benchmark",
        "src/calculator.py",
        fixed_calculator_code,
    )
    print(result)