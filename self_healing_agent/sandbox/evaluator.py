from __future__ import annotations

import ast
import difflib
from pathlib import Path
import shutil
from subprocess import CompletedProcess, run
import tempfile
from pprint import pprint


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


def _sanitize_markdown_code_fences(new_file_content: str) -> str:
    cleaned_code = new_file_content.strip()
    if cleaned_code.startswith("```python"):
        cleaned_code = cleaned_code[len("```python") :]
    elif cleaned_code.startswith("```"):
        cleaned_code = cleaned_code[len("```") :]

    if cleaned_code.endswith("```"):
        cleaned_code = cleaned_code[: -len("```")]

    return cleaned_code.strip()


def _resolve_target_relative_path(repo_path: Path, file_to_modify: str) -> Path:
    requested = Path(file_to_modify)
    if requested.is_absolute():
        try:
            return requested.resolve().relative_to(repo_path.resolve())
        except ValueError:
            # Fall back to filename inside repo if an external absolute path was passed.
            return Path(requested.name)
    return requested


def _count_changed_lines(original_code: str, cleaned_code: str) -> int:
    diff = difflib.unified_diff(
        original_code.splitlines(),
        cleaned_code.splitlines(),
        lineterm="",
    )
    changed = 0
    for line in diff:
        if line.startswith(("---", "+++", "@@")):
            continue
        if line.startswith("+") or line.startswith("-"):
            changed += 1
    return changed


def validate_patch_policy(original_code: str, cleaned_code: str, file_path: str) -> tuple[bool, str]:
    if not cleaned_code.strip():
        return False, "Policy Gate Rejected: Empty patch content"

    blocked_paths = [".github/workflows", ".env"]
    normalized_file_path = file_path.replace("\\", "/").lower().lstrip("/")
    for blocked in blocked_paths:
        blocked_norm = blocked.lower().lstrip("/")
        if normalized_file_path == blocked_norm or normalized_file_path.startswith(f"{blocked_norm}/"):
            return False, f"Policy Gate Rejected: Blocked path '{file_path}'"

    try:
        ast.parse(cleaned_code)
    except SyntaxError as e:
        return False, f"Policy Gate Rejected: SyntaxError: {e}"

    changed_lines = _count_changed_lines(original_code, cleaned_code)
    if changed_lines > 150:
        return False, f"Policy Gate Rejected: Too many changed lines ({changed_lines} > 150)"

    return True, "Policy Gate Passed"


def _run_pytest(repo_path: Path, command: list[str]) -> CompletedProcess[str]:
    return run(
        command,
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=False,
    )


def _find_related_test_paths(repo_path: Path, target_module: str) -> list[str]:
    tests_root = repo_path / "tests"
    if not tests_root.exists():
        return []

    related_tests = []
    for test_file in tests_root.rglob("test_*.py"):
        try:
            content = test_file.read_text(encoding="utf-8")
        except OSError:
            continue

        if (
            f"from {target_module} import" in content
            or f"import {target_module}" in content
            or target_module in content
        ):
            related_tests.append(str(test_file.relative_to(repo_path)).replace("\\", "/"))

    return sorted(set(related_tests))


def evaluate_patch(
    source_repo_path: str,
    file_to_modify: str,
    new_file_content: str,
    target_test: str | None = None,
) -> dict:
    repo_path = _resolve_repo_path(source_repo_path)
    target_relative_path = _resolve_target_relative_path(repo_path, file_to_modify)
    target_file = (repo_path / target_relative_path).resolve()

    cleaned_code = _sanitize_markdown_code_fences(new_file_content)
    original_code = ""
    if target_file.exists():
        original_code = target_file.read_text(encoding="utf-8")

    policy_passed, policy_reason = validate_patch_policy(
        original_code=original_code,
        cleaned_code=cleaned_code,
        file_path=str(target_relative_path),
    )
    if not policy_passed:
        return {
            "success": False,
            "policy_passed": False,
            "pytest_returncode": -1,
            "pytest_stdout": "",
            "pytest_stderr": policy_reason,
        }

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        isolated_repo = temp_root / repo_path.name

        shutil.copytree(
            repo_path,
            isolated_repo,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".venv", "chroma_db"),
        )

        isolated_target_file = isolated_repo / target_relative_path
        isolated_target_file.parent.mkdir(parents=True, exist_ok=True)
        isolated_target_file.write_text(cleaned_code + "\n", encoding="utf-8")

        pytest_cmd = ["pytest", "-q"]

        if target_test:
            requested_test = Path(target_test)
            if requested_test.is_absolute():
                try:
                    requested_test = requested_test.resolve().relative_to(repo_path.resolve())
                except ValueError:
                    requested_test = Path(requested_test.name)
            test_candidate = isolated_repo / requested_test
            if test_candidate.exists():
                pytest_cmd = ["pytest", "-q", str(requested_test).replace("\\", "/")]
            else:
                related_tests = _find_related_test_paths(isolated_repo, target_relative_path.stem)
                if related_tests:
                    pytest_cmd = ["pytest", "-q", *related_tests]
        else:
            related_tests = _find_related_test_paths(isolated_repo, target_relative_path.stem)
            if related_tests:
                pytest_cmd = ["pytest", "-q", *related_tests]

        pytest_result = _run_pytest(isolated_repo, pytest_cmd)

        return {
            "success": pytest_result.returncode == 0,
            "policy_passed": True,
            "source_repo_path": str(repo_path),
            "file_to_modify": str(target_relative_path).replace("\\", "/"),
            "pytest_returncode": pytest_result.returncode,
            "pytest_stdout": pytest_result.stdout,
            "pytest_stderr": pytest_result.stderr,
            "cleaned_code": cleaned_code,
        }


if __name__ == "__main__":
    fixed_calculator_code = """class Calculator:
    def add(self, a, b):
        return a + b

    def subtract(self, a, b):
        return a - b

    def multiply(self, a, b):
        return a * b

    def divide(self, a, b):
        return a / b
"""

    result = evaluate_patch(
        "../cicd-benchmark",
        "src/calculator.py",
        fixed_calculator_code,
    )
    pprint(result)