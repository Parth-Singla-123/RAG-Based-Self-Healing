import csv
import os
import subprocess
import time
from pathlib import Path


def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_env_file()

from self_healing_agent.agent.graph import app as graph_app
from self_healing_agent.evaluation.benchmark_logs import BENCHMARK_LOGS


def run_evaluation():
    results = []
    repo_path = os.path.abspath("cicd-benchmark")

    for bug_name, error_log in BENCHMARK_LOGS.items():
        start_time = time.time()

        initial_state = {
            "repo_path": repo_path,
            "log_content": error_log,
            "attempts": 0,
        }

        final_state = graph_app.invoke(initial_state)

        end_time = time.time()
        latency = end_time - start_time

        success = final_state.get("sandbox_success", False)
        attempts = final_state.get("attempts", 0)

        results.append(
            {
                "bug_name": bug_name,
                "success": success,
                "attempts": attempts,
                "latency_seconds": round(latency, 2),
            }
        )

        # Reset repository between benchmark runs for a clean state.
        subprocess.run(["git", "reset", "--hard"], cwd=repo_path, check=False)
        subprocess.run(["git", "clean", "-fd"], cwd=repo_path, check=False)

    output_file = "ieee_evaluation_results.csv"
    with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Bug Name", "Success", "Attempts Required", "Latency (s)"])
        for row in results:
            writer.writerow(
                [
                    row["bug_name"],
                    row["success"],
                    row["attempts"],
                    row["latency_seconds"],
                ]
            )

    total = len(results)
    successful = sum(1 for row in results if row["success"])
    success_rate = (successful / total * 100) if total else 0.0
    avg_latency = (sum(row["latency_seconds"] for row in results) / total) if total else 0.0

    print("=" * 48)
    print("Evaluation Summary")
    print("=" * 48)
    print(f"Total Bugs Evaluated: {total}")
    print(f"Total Success Rate: {success_rate:.2f}%")
    print(f"Average Latency: {avg_latency:.2f}s")
    print(f"Results CSV: {os.path.abspath(output_file)}")


if __name__ == "__main__":
    run_evaluation()
