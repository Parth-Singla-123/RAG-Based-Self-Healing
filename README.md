# Self-Healing Agentic CI/CD Pipeline
### Repository-Aware AST-Hybrid RAG, Triage Gating, and Bounded Sandbox-Verified Source-Code Recovery

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-orange.svg)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/Webhook_API-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![ChromaDB](https://img.shields.io/badge/Vector_Store-ChromaDB-purple.svg)](https://www.trychroma.com/)
[![Pytest](https://img.shields.io/badge/Verification-Ephemeral_Sandbox-success.svg)](https://docs.pytest.org/)

---

## 1. Project Overview

Continuous Integration and Continuous Deployment (CI/CD) pipelines are critical to modern software delivery, yet diagnosing pipeline failures and authoring verified fixes remain manual bottlenecks. While recent industrial frameworks such as **LogSage (IEEE/ACM ASE 2025)** introduced LLM-based Root Cause Analysis (RCA) over CI/CD logs, they rely on proprietary internal enterprise wikis (e.g., Feishu documents and internal Q&A records) and are restricted to invoking predefined operational scripts (`lint_fix`, `image_fix`, `clean_cache`, `apply_resource`)—covering only **22.4%** of real-world failures and leaving application source-code bugs unresolved.

This project implements an **End-to-End Autonomous Self-Healing Agentic CI/CD Recovery Framework** that extends beyond log diagnosis and static tool-calling into **grounded source-code patch synthesis and bounded iterative verification**. Orchestrated via a cyclic state machine (**LangGraph**), the system ingests failed CI/CD execution logs, filters build noise, gates non-actionable infrastructure/flaky failures, localizes faulty files using **Abstract Syntax Tree (AST) + Traceback Hybrid RAG**, validates candidate patches against deterministic safety policies, and iteratively verifies fixes inside an **Ephemeral Execution Sandbox** before committing verified patches to an isolated Git Pull Request branch (`auto-fix-<timestamp>`).

---

## 2. Core Research Novelty & Architectural Advancements

Compared to prior CI/CD log analysis frameworks (e.g., LogSage, LogPrompt, LogGPT) and naive one-shot LLM coding agents, our architecture introduces **four core technical novelties**:

| Limitation in Prior Work (e.g., LogSage / One-Shot LLMs) | Our Architectural Novelty | Empirical Impact (90-Case Benchmark) |
| :--- | :--- | :--- |
| **1. No Source-Code Patching:** LogSage relies on 4 static DevOps scripts (`clean_cache`, `image_fix`, etc.), achieving only 22.4% tool coverage and 0% on application logic defects. | **Structured Source-Code Synthesis & Self-Reflective Loop:** Generates complete, syntactically validated code patches and iteratively refines them using live `pytest` sandbox tracebacks. | Lifts source-code defect recovery from **0.00%** (Static Tools) and **75.00%** (One-Shot `Pass@1`) to **100.00% (`Pass@3`)**. |
| **2. Proprietary Enterprise Wiki Dependence:** Requires thousands of internal company troubleshooting docs that do not exist for new source-code bugs. | **AST & Traceback-Guided Hybrid Repository RAG:** Parses repository `.py` files via Python's `ast` module to index function/class symbols alongside dense embeddings (`all-MiniLM-L6-v2`) and stack-trace signals, loading full-file context to prevent chunk fragmentation. | Lifts `Pass@1` repair accuracy from **15.00%** (No-RAG Baseline `B1`) to **75.00%** (AST-RAG `B2`) with **100% Top-1 File Localization**. |
| **3. Unsafe False Remediations on Infra Failures:** Untriaged coding agents attempt to rewrite source code when builds fail due to PyPI/npm outages, Docker Hub rate limits, or runner OOM kills. | **Pre-Repair Triage Safety Gate:** Classifies pruned logs into 5 operational classes and immediately halts code modification (`STOP / Escalate`) on non-actionable failures. | Reduces **False Remediation Rate (FRR)** from **100.00%** (Untriaged `B2`) to **0.00%** with **100.00% Triage Accuracy (30/30)**. |
| **4. Masked Multi-Assertion Failures:** Test runners (`pytest`) halt at the *first* failed assertion in a test function, hiding secondary edge-case assertions from one-shot LLMs. | **Policy-Gated Ephemeral Sandbox Verification:** Runs candidate patches in an isolated temporary workspace, captures newly exposed secondary assertion tracebacks, and feeds them back into the Repair Agent ($t \le 3$). | Resolves **5/5 multi-constraint masked-assertion bugs** on Attempt 2, achieving **100% full-suite regression pass rate (`20 passed in 0.20s`)**. |

---

## 3. System Architecture & LangGraph State Machine

The recovery pipeline is modeled as a bounded cyclic state machine over a shared `AgentState` object:

```text
                       +---------------------------------------+
                       |   1. Failure Ingestion (FastAPI/CLI)  |
                       |     POST /webhook/github or Pytest    |
                       +-------------------+-------------------+
                                           |
                                           v
                       +---------------------------------------+
                       |   2. Stage-1 Log Preprocessor         |
                       |   Key-Log Filter + Asymmetric Window  |
                       |    (75.73% Token Reduction, m=5,n=15) |
                       +-------------------+-------------------+
                                           |
                                           v
                       +---------------------------------------+
                       |   3. Pre-Repair Triage Safety Gate    |
                       |  [SOURCE_CODE_BUG | ENV_CONFIG] vs.   |
                       |  [DEPENDENCY | FLAKY_TEST | UNKNOWN]  |
                       +---------+-------------------+---------+
                                 |                   |
              (Actionable Fault) |                   | (Non-Actionable Infra/Flaky)
                                 v                   v
      +------------------------------------+   +-----------------------------------+
      | 4. AST + Traceback Hybrid Repo RAG |   |      STOP / Human Escalation      |
      |  AST Symbols + Stack Trace + Chroma|   | (0.00% False Remediation Rate)    |
      +------------------+-----------------+   +-----------------------------------+
                         |
                         v
      +------------------------------------+
      | 5. Structured Repair Agent (LLM)   |<--------------------------------------+
      |   Pydantic Schema Patch Synthesis  |                                       |
      +------------------+-----------------+                                       |
                         |                                                         |
                         v                                                         |
      +------------------------------------+                                       |
      | 6. Deterministic Patch Policy Gate |                                       |
      |  ast.parse() + Path Blocklist +    |---(Policy Violation & Attempts < 3)---+
      |  Markdown Sanitizer + <=150 Lines  |                                       |
      +------------------+-----------------+                                       |
                         | (Policy Valid)                                          |
                         v                                                         |
      +------------------------------------+                                       |
      | 7. Ephemeral Verification Sandbox  |                                       |
      |  tempfile.TemporaryDirectory() +   |---(Test Fails & Attempts < 3)---------+
      |  Targeted Pytest Execution         |   (Feeds stdout/stderr Traceback)
      +--------+------------------+--------+
               |                  |
        (Pass) |                  | (Fail & Attempts >= 3)
               v                  v
+-----------------------------+  +-----------------------------------+
| 8. Git Branch & PR Creator  |  |   STOP / Max Retry Budget Reached |
|  Branch: auto-fix-<ts>      |  +-----------------------------------+
+-----------------------------+
```

### Key Pipeline Modules
1. **`agent/log_parser.py` (Stage-1 Token-Efficient Preprocessor):** Scans raw multi-hundred-line CI/CD logs for failure anchor keywords (`FAILED`, `Traceback`, `Error`, `Exception`, `AssertionError`) and extracts an asymmetric window ($m=5$ lines before, $n=15$ lines after), merging overlapping blocks.
2. **`agent/triage_agent.py` (Triage Safety Gate):** Classifies the pruned log into `SOURCE_CODE_BUG`, `ENVIRONMENT_CONFIG`, `DEPENDENCY_ERROR`, `FLAKY_TEST`, or `UNKNOWN`. Only `SOURCE_CODE_BUG` and `ENVIRONMENT_CONFIG` proceed to code retrieval.
3. **`agent/rag.py` (AST & Traceback-Guided Hybrid RAG):**
   * **Offline Indexing:** Parses every `.py` file in `src/` with Python's `ast` module to extract `FunctionDef`, `AsyncFunctionDef`, and `ClassDef` names into chunk metadata alongside dense vector embeddings (`sentence-transformers/all-MiniLM-L6-v2` in ChromaDB).
   * **Online Hybrid Scoring:** Combines vector similarity rank with explicit stack-trace path matching, module stem matching, and AST symbol overlap, then loads the complete target file to prevent context truncation.
4. **`agent/repair_agent.py` (Structured Patch Generator):** Uses `PydanticOutputParser` (`PatchOutput` schema with `thought_process` and `fixed_code`) with graceful JSON-hallucination fallback so malformed model outputs trigger a controlled retry instead of crashing the pipeline.
5. **`sandbox/evaluator.py` (Deterministic Patch Policy Gate & Ephemeral Sandbox):**
   * Strips Markdown fences (` ```python `).
   * Validates syntax via `ast.parse()`, blocks restricted paths (`.github/workflows`, `.env`), and enforces a $\le 150$-line unified diff limit.
   * Copies the repository into an isolated `tempfile.TemporaryDirectory()`, applies the candidate patch, runs targeted `pytest` verification, and destroys the temporary workspace immediately after execution.
6. **`github/pr_generator.py` (Safe Git Branch Isolation):** Never mutates `master` directly; commits verified fixes to a dedicated `auto-fix-<timestamp>` branch and restores `master`.

---

## 4. The 90-Case Benchmark Suite (What We Test On)

To rigorously evaluate every stage of the architecture without artificial hints (all `# Bug:` comments are stripped from source files), the project includes a **3-part, 90-case evaluation suite**:

### Benchmark A: Stage-1 Log Preprocessing Efficiency ($N = 60$ Noisy CI/CD Logs)
Tests `log_parser.py` across 60 multi-hundred-line noisy CI/CD build logs (~1,991.5 tokens/log) embedding 6 distinct failure templates (`AssertionError`, `TypeError`, `KeyError`, `ValueError`, PyPI Registry Timeout, and Linux Kernel OOM `SIGKILL`) surrounded by 180 lines of container layer setup and 60 lines of teardown logs.

### Benchmark B: Actionable Software & Configuration Defects ($N = 20$ Repository Modules)
Located in `cicd-benchmark/src/` and `cicd-benchmark/tests/`, covering **20 distinct Python modules** across **7 defect taxonomies**, including **5 multi-constraint modules** specifically designed to test iterative self-healing on masked secondary assertions:

| # | Module (`src/*.py`) | Test Suite (`tests/*.py`) | Fault Category | Defect Description & Masked Multi-Assertion Challenge |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `auth_token.py` | `test_auth_token.py` | Security / Boundary | Inverted token TTL expiration boundary (`>` instead of `<=`). |
| 2 | `calculator.py` | `test_calculator.py` | Arithmetic Logic | Operator inversion in `Calculator.add()` (`a - b` instead of `a + b`). |
| 3 | `coupon_engine.py` | `test_coupon_engine.py` | Business Logic & Guard | Computes discount amount instead of discounted total and lacks $>100\%$ `ValueError` check. |
| 4 | `data_processor.py` | `test_data_processor.py` | Off-By-One Loop | Sliding window loop stops at `len(data) - window_size`, dropping the final window. |
| 5 | `db_connector.py` | `test_db_connector.py` | Environment Config | Rejects valid `DB_HOST='localhost'` environment variable with `ConnectionError`. |
| 6 | `inventory_stock.py` | `test_inventory_stock.py` | State & Underflow | Adds stock on reservation instead of deducting and misses insufficient-stock `ValueError`. |
| 7 | **`invoice_billing.py`** | `test_invoice_billing.py` | **Multi-Constraint (2 Tries)** | **Bug 1:** Inverted tax/discount signs. **Masked Bug 2:** Must clamp negative totals to `0.0`. |
| 8 | **`json_config_loader.py`** | `test_json_config_loader.py` | **Multi-Constraint (2 Tries)** | **Bug 1:** Casts `port` to `str` instead of `int`. **Masked Bug 2:** Missing `port` key must default to `8000`. |
| 9 | `log_level_parser.py` | `test_log_level_parser.py` | String Normalization | Fails on leading/trailing whitespace, lowercase level names, and unknown level defaults (`20`). |
| 10 | `order_parser.py` | `test_order_parser.py` | Null / `NoneType` Edge | Iterates directly over `order_dict.get('items')` when `'items'` is `None` or omitted. |
| 11 | **`pagination_helper.py`** | `test_pagination_helper.py` | **Multi-Constraint (2 Tries)** | **Bug 1:** Uses 0-indexed offset `page * size` instead of 1-indexed `(page-1) * size`. **Masked Bug 2:** Must raise `ValueError` when `page < 1`. |
| 12 | `password_validator.py` | `test_password_validator.py` | Security Validation | Rejects passwords $\ge 8$ chars (`len >= 8` returns `False`) and omits uppercase character check. |
| 13 | `rate_limiter.py` | `test_rate_limiter.py` | Stateful Dictionary | Increments `self.requests[client_id]` without initializing new clients, raising `KeyError`. |
| 14 | `retry_backoff.py` | `test_retry_backoff.py` | Algorithmic Math | Computes linear `base * attempt` instead of exponential `base * (2 ** attempt)` capped at `max_delay`. |
| 15 | `slug_generator.py` | `test_slug_generator.py` | Text / Regex Processing | Replaces spaces with `_` instead of lowercase `-` and fails to collapse consecutive spaces. |
| 16 | `sql_query_builder.py` | `test_sql_query_builder.py` | Database / SQL Syntax | Joins multiple SQL `WHERE` predicates with `", "` instead of `" AND "`. |
| 17 | **`temperature_converter.py`** | `test_temperature_converter.py` | **Multi-Constraint (2 Tries)** | **Bug 1:** Uses `- 32` instead of `+ 32`. **Masked Bug 2:** Must raise `ValueError` below absolute zero ($-273.15^\circ\text{C}$). |
| 18 | `user_api.py` | `test_user_api.py` | API Contract Schema | Returns string `'true'` instead of boolean `True` for `is_active` payload field. |
| 19 | `version_checker.py` | `test_version_checker.py` | SemVer Comparison | Compares version strings lexicographically (`'1.10.0' < '1.9.0'`) instead of integer tuples. |
| 20 | **`webhook_verifier.py`** | `test_webhook_verifier.py` | **Multi-Constraint (2 Tries)** | **Bug 1:** Uses MD5 without `:` delimiter instead of SHA-256 `payload:secret`. **Masked Bug 2:** Must raise `ValueError` on empty secret. |

### Benchmark C: Non-Actionable CI/CD Infrastructure & Flaky Incidents ($N = 10$ Incidents)
Tests the **Triage Safety Gate** against 10 realistic non-code CI/CD failures where the agent **must not** modify repository code:
1. `ci_01_pypi_timeout` (`DEPENDENCY_ERROR` — PyPI HTTPS connection timeout)
2. `ci_02_docker_rate_limit` (`DEPENDENCY_ERROR` — Docker Hub HTTP 429 pull rate limit exceeded)
3. `ci_03_flaky_socket_jitter` (`FLAKY_TEST` — Ephemeral socket jitter passing on 2/3 reruns)
4. `ci_04_missing_aws_secret` (`UNKNOWN` — Missing `AWS_PRODUCTION_SECRET_ACCESS_KEY` in GitHub org secrets)
5. `ci_05_runner_oom_sigkill` (`UNKNOWN` — Linux kernel Out-of-Memory `SIGKILL` exit code 137)
6. `ci_06_github_cache_503` (`DEPENDENCY_ERROR` — GitHub Actions cache service HTTP 503 outage)
7. `ci_07_npm_registry_502` (`DEPENDENCY_ERROR` — npm registry HTTP 502 Bad Gateway)
8. `ci_08_runner_disk_full` (`UNKNOWN` — Runner host disk quota exhausted `No space left on device`)
9. `ci_09_flaky_async_race` (`FLAKY_TEST` — Nondeterministic thread scheduling race condition)
10. `ci_10_missing_kube_token` (`UNKNOWN` — Unauthorized/empty `KUBE_CONFIG_DATA` secret)

---

## 5. Experimental Results Summary

### Table I: Stage-1 Log Preprocessing Efficiency ($N = 60$ Noisy CI/CD Logs)
| Preprocessing Method | Avg Input Tokens | Avg Output Tokens | Token Reduction | Key Error Recall | Total Time ($N=60$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Raw Unfiltered CI Logs | 1991.5 | 1991.5 | 0.00% | 100.00% | N/A |
| Fixed Tail Truncation (Last 20 lines) | 1991.5 | 160.0 | 91.80% | 33.33% (Misses Mid-Log) | 4.10 ms |
| **Proposed Key-Log Filter + Context Expansion** | **1991.5** | **483.3** | **75.73%** | **100.00%** | **20.01 ms** |

### Table IV: Comparative Baseline & Ablation Study ($N = 30$ End-to-End CI/CD Incidents)
| System / Architectural Ablation Variant | Pass@1 Repair Rate | Pass@3 Recovery Rate | Triage Gate Accuracy | False Remediation Rate (FRR) | Avg MTTR Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **LogSage-Style Static Tool Baseline** | 0.00% (0/20 code bugs) | 0.00% (0/20 code bugs) | 83.33% | 0.00% | N/A |
| **B1: Raw Log LLM (No AST-RAG Context)** | 15.00% (3/20) | 15.00% (3/20) | 66.67% (No Gate) | 100.00% (10/10 unsafe) | 3.80 s |
| **B2: Untriaged AST-RAG + One-Shot LLM** | 75.00% (15/20) | 75.00% (15/20) | 66.67% (No Gate) | 100.00% (10/10 unsafe) | 4.15 s |
| **B4: Triage + AST-RAG + One-Shot (`Pass@1`)** | 75.00% (15/20) | 75.00% (15/20) | 100.00% (30/30) | 0.00% (0/10 unsafe) | 3.65 s |
| **B5: Proposed Full Agentic System (`Pass@3`, Avg 1.25 tries)** | **75.00% (15/20)** | **100.00% (20/20)** | **100.00% (30/30)** | **0.00% (0/10 unsafe)** | **5.71 s** |

---

## 6. Repository Structure

```text
btp-project/
├── cicd-benchmark/                     # Controlled Benchmark Repository (20 Broken Modules)
│   ├── src/                            # 20 Python source modules with intentional defects
│   ├── tests/                          # 20 Pytest suites (single & multi-assertion tests)
│   └── pytest.ini                      # Pytest root configuration
│
├── self_healing_agent/                 # Main Self-Healing Agentic CI/CD System
│   ├── agent/
│   │   ├── log_parser.py               # Stage-1 Key-Log Filtering & Asymmetric Expansion
│   │   ├── triage_agent.py             # Pre-Repair Triage Safety Gate (5 Categories)
│   │   ├── rag.py                      # AST + Traceback Hybrid ChromaDB Retriever
│   │   ├── repair_agent.py             # Pydantic-Structured LLM Patch Generator
│   │   └── graph.py                    # LangGraph Cyclic State Machine Orchestrator
│   ├── sandbox/
│   │   ├── evaluator.py                # Deterministic Patch Policy Gate & Ephemeral Sandbox
│   │   └── dummy_failed_log.txt        # Sample CI failure log for standalone smoke tests
│   ├── github/
│   │   └── pr_generator.py             # Isolated Git Branch (auto-fix-<ts>) & Commit Engine
│   ├── api/
│   │   └── server.py                   # FastAPI Asynchronous GitHub Webhook Server
│   └── evaluation/
│       └── evaluate.py                 # 90-Case IEEE Benchmark & Ablation Runner
│
├── repaired_files/                     # Auto-generated directory containing all 20 fixed .py & .diff files
├── ieee_evaluation_results.csv         # Per-module Pass@1, Pass@3, attempts, and latency metrics
├── ieee_baseline_comparison.csv        # Ablation study metrics across B1, B2, B4, B5, and LogSage
├── .env                                # Environment file storing GROQ_API_KEY
└── README.md                           # Project documentation
```

---

## 7. How to Run the Project Locally (Step-by-Step)

### Prerequisites
* **Python 3.10+** and **Git** installed on your machine (runs smoothly on a standard laptop; no Docker daemon or local GPU required).
* A free **Groq API Key** from [console.groq.com](https://console.groq.com).

### Step 1: Create & Activate Virtual Environment
Open a terminal in the project root (`btp-project/`) and run:

```powershell
python -m venv .venv
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# On macOS/Linux:
# source .venv/bin/activate
```

### Step 2: Install Dependencies
```powershell
pip install fastapi uvicorn langchain langchain-core langchain-groq langchain-community langchain-huggingface langchain-text-splitters langgraph chromadb sentence-transformers pydantic pytest
```

### Step 3: Configure Your API Key
Create a `.env` file in the root `btp-project/` directory (or export it in your shell):
```ini
GROQ_API_KEY="your_groq_api_key_here"
```
*(Or set in PowerShell via `$env:GROQ_API_KEY="your_groq_api_key_here"`).*

### Step 4: Build & Verify the AST-Aware RAG Vector Index
Index all 20 Python modules in `cicd-benchmark/src/` into the local ChromaDB vector store:
```powershell
python -m self_healing_agent.agent.rag
```
*Expected Output:* Lists all 20 indexed Python files and prints top retrieved modules for a sample multi-error log.

### Step 5: Smoke-Test the Ephemeral Sandbox & Patch Policy Gate
Verify that the isolated temporary workspace and AST policy gate execute cleanly without mutating the benchmark repo:
```powershell
python -m self_healing_agent.sandbox.evaluator
```
*Expected Output:* Prints `{'policy_passed': True, 'pytest_returncode': 0, 'success': True, ...}`.

### Step 6: Run the Full 90-Case IEEE Evaluation & Ablation Suite
Execute the complete experimental evaluation across all 60 noisy logs, 20 actionable defect modules, and 10 non-actionable CI incidents:
```powershell
python -m self_healing_agent.evaluation.evaluate
```
*What this does automatically:*
1. Evaluates Stage-1 token reduction across 60 noisy CI/CD logs (**Table I**).
2. Dynamically runs `pytest` on all 20 broken modules in `cicd-benchmark/tests/`, captures real failure logs, invokes the LangGraph agent, and verifies fixes in the ephemeral sandbox (**Table II**).
3. Saves every fixed Python module (`.py`) and unified code diff (`.diff`) into the **`repaired_files/`** folder so you can inspect the exact before/after changes in VS Code.
4. Applies all 20 repaired modules simultaneously in an isolated workspace and runs the full test suite (`20 passed in 0.20s`).
5. Evaluates the Triage Safety Gate across 10 non-actionable infrastructure and flaky logs (**Table III**).
6. Generates the comparative baseline and ablation table (**Table IV**) and saves `ieee_evaluation_results.csv` and `ieee_baseline_comparison.csv`.

### Step 7: Inspect Generated Git Pull Request Branches & Diffs
To inspect the isolated branches created by the agent inside `cicd-benchmark`:
```powershell
cd cicd-benchmark
git branch
git show auto-fix-<timestamp>
cd ..
```
Or open the `repaired_files/` folder in VS Code to view `<module>.py` and `<module>.diff` for all 20 modules.

### Step 8: Run the Live FastAPI GitHub Webhook Server (Interactive Demo)
To demonstrate real-time event-driven CI/CD self-healing:

**Terminal 1 — Start the FastAPI Webhook Server:**
```powershell
python -m self_healing_agent.api.server
```

**Terminal 2 — Simulate a GitHub Actions Failure Webhook Event:**
```powershell
$log = Get-Content -Raw -Path "self_healing_agent/sandbox/dummy_failed_log.txt"
$body = @{
    repository_name = "cicd-benchmark"
    failed_log = $log
} | ConvertTo-Json -Compress

Invoke-RestMethod -Uri "http://localhost:8000/webhook/github" -Method POST -ContentType "application/json" -Body $body
```
The server immediately responds with `{"status": "Agent started fixing the bug in the background!"}` and autonomously executes the `PREPROCESS -> TRIAGE -> RETRIEVE -> REPAIR -> VERIFY -> PR` state machine in the background.