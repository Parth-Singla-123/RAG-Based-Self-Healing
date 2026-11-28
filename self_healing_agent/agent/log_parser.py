from __future__ import annotations

from pathlib import Path


def preprocess_raw_log(raw_log: str) -> str:
    lines = raw_log.splitlines()

    keywords = ("FAILED", "Traceback", "Error", "Exception")
    matched_indexes = []

    for index, line in enumerate(lines):
        if any(keyword in line for keyword in keywords):
            start_index = max(0, index - 5)
            end_index = min(len(lines), index + 16)
            matched_indexes.extend(range(start_index, end_index))

    if not matched_indexes:
        return raw_log.strip()

    ordered_indexes = sorted(set(matched_indexes))
    return "\n".join(lines[index] for index in ordered_indexes)


def extract_error_context(log_file_path: str) -> str:
    log_path = Path(log_file_path)
    return preprocess_raw_log(log_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    default_log_path = Path(__file__).resolve().parent.parent / "sandbox" / "dummy_failed_log.txt"
    print(extract_error_context(str(default_log_path)))