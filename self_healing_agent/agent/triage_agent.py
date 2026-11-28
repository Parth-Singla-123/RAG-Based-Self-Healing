from __future__ import annotations

import os
from pathlib import Path

from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq


def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

llm = ChatGroq(model_name="openai/gpt-oss-120b", temperature=0)

VALID_CATEGORIES = [
    "SOURCE_CODE_BUG",
    "ENVIRONMENT_CONFIG",
    "DEPENDENCY_ERROR",
    "FLAKY_TEST",
    "UNKNOWN",
]


def triage_failure(extracted_log: str) -> str:
    prompt = PromptTemplate.from_template(
        "You are a CI/CD failure triage agent.\n"
        "Read the following CI/CD error log and classify the root cause into EXACTLY ONE of these categories:\n"
        "- SOURCE_CODE_BUG: Pytest assertion failures, TypeError, KeyError, ValueError, logic bugs, or defects in repository Python files.\n"
        "- ENVIRONMENT_CONFIG: Python test failure in tests/test_*.py caused by localhost or host configuration check in repository code.\n"
        "- DEPENDENCY_ERROR: External package registry timeouts (PyPI/npm), Docker Hub 429 pull rate limits, or external service 503 outages.\n"
        "- FLAKY_TEST: Nondeterministic timing/race jitter or transient socket spikes that pass on reproduction reruns.\n"
        "- UNKNOWN: Missing GitHub Actions organization secrets/credentials (e.g. AWS/cloud secrets not set), runner out-of-memory (OOM/SIGKILL), or hardware disk full.\n\n"
        "IMPORTANT: If a log mentions missing GitHub Actions organization secrets, cloud credentials, or runner OOM/hardware errors without a Python test file failure, you MUST classify it as UNKNOWN.\n"
        "Return ONLY the category name and nothing else.\n\n"
        "Log:\n{log}"
    )
    chain = prompt | llm
    result = chain.invoke({"log": extracted_log})
    raw_text = str(result.content).strip().upper()

    for category in VALID_CATEGORIES:
        if category in raw_text:
            return category
    return "UNKNOWN"
