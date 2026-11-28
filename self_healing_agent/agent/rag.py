import ast
import glob
from pathlib import Path
import re

from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


def _resolve_repo_path(repo_path: str) -> Path:
    repo_root = Path(repo_path)
    if repo_root.is_absolute():
        return repo_root

    candidates = [
        (Path.cwd() / repo_root).resolve(),
        (Path(__file__).resolve().parent / repo_root).resolve(),
        (Path(__file__).resolve().parent.parent / repo_root).resolve(),
        (Path(__file__).resolve().parent.parent.parent / repo_root).resolve(),
    ]
    for candidate in candidates:
        if (candidate / "src").exists():
            return candidate
    return candidates[0]


def _extract_symbols_from_source(source_code: str) -> list[str]:
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return []

    symbols = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.append(node.name)

    # Preserve order while removing duplicates.
    seen = set()
    ordered = []
    for symbol in symbols:
        if symbol not in seen:
            seen.add(symbol)
            ordered.append(symbol)
    return ordered


def _extract_trace_signals(error_log: str) -> dict:
    file_path_matches = re.findall(r"[\w./\\-]+\.py", error_log)
    traceback_in_matches = re.findall(r"in\s+([a-zA-Z_][a-zA-Z0-9_]*)", error_log)
    callable_matches = re.findall(r"([a-zA-Z_][a-zA-Z0-9_]*)\(", error_log)
    test_module_matches = re.findall(r"test_([a-zA-Z0-9_]+)\.py", error_log)

    normalized_paths = []
    for match in file_path_matches:
        normalized_paths.append(match.replace("\\", "/").lower())

    # Preserve order while removing duplicates.
    def _ordered_unique(items: list[str]) -> list[str]:
        seen = set()
        ordered = []
        for item in items:
            if item not in seen:
                seen.add(item)
                ordered.append(item)
        return ordered

    symbols = _ordered_unique(traceback_in_matches + callable_matches)
    fallback_modules = _ordered_unique(test_module_matches)
    paths = _ordered_unique(normalized_paths)

    return {
        "paths": paths,
        "symbols": symbols,
        "fallback_modules": fallback_modules,
    }


def index_repository(repo_path: str):
    repo_root = _resolve_repo_path(repo_path)

    python_files = glob.glob(str(repo_root / "src" / "**" / "*.py"), recursive=True)
    if not python_files:
        raise ValueError(f"No Python source files found under: {repo_root / 'src'}")

    documents = []
    for file_path in python_files:
        source_path = Path(file_path)
        content = source_path.read_text(encoding="utf-8")
        symbols = _extract_symbols_from_source(content)
        rel_path = str(source_path.relative_to(repo_root)).replace("\\", "/")

        metadata = {
            "source": str(source_path),
            "rel_path": rel_path,
            "module": source_path.stem,
            "symbols": ",".join(symbols),
        }
        documents.append((content, metadata))

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    chunks = []
    for content, metadata in documents:
        for chunk in splitter.split_text(content):
            chunks.append({"page_content": chunk, "metadata": metadata})

    if not chunks:
        raise ValueError(f"No indexable code chunks were generated from: {repo_root / 'src'}")

    vector_store = Chroma.from_texts(
        texts=[chunk["page_content"] for chunk in chunks],
        metadatas=[chunk["metadata"] for chunk in chunks],
        embedding=embeddings,
        persist_directory="./chroma_db",
    )


def retrieve_context(error_log: str) -> dict:
    contexts = retrieve_contexts(error_log, max_files=1)
    if not contexts:
        return {"file_path": "", "code_content": ""}
    return contexts[0]


def retrieve_contexts(error_log: str, max_files: int = 3) -> list[dict]:
    vector_store = Chroma(
        persist_directory="./chroma_db",
        embedding_function=embeddings,
    )

    trace_signals = _extract_trace_signals(error_log)
    results = vector_store.similarity_search(error_log, k=15)
    if not results:
        return []

    # Collapse to one candidate per source file and retain the best vector rank.
    candidates = {}
    for rank, doc in enumerate(results):
        source = doc.metadata.get("source", "")
        if not source:
            continue
        if source not in candidates or rank < candidates[source]["vector_rank"]:
            candidates[source] = {"doc": doc, "vector_rank": rank}

    path_signals = trace_signals["paths"]
    symbol_signals = {s.lower() for s in trace_signals["symbols"]}
    fallback_modules = {m.lower() for m in trace_signals["fallback_modules"]}

    scored = []
    for source, item in candidates.items():
        doc = item["doc"]
        vector_rank = item["vector_rank"]
        metadata = doc.metadata

        rel_path = str(metadata.get("rel_path", "")).replace("\\", "/").lower()
        module = str(metadata.get("module", "")).lower()
        source_norm = source.replace("\\", "/").lower()

        symbols_csv = str(metadata.get("symbols", ""))
        file_symbols = [s.strip().lower() for s in symbols_csv.split(",") if s.strip()]

        score = 0.0

        # Vector contribution: better ranks get larger boosts.
        score += max(0.0, 15.0 - float(vector_rank))

        # Traceback file-path signals.
        for path_signal in path_signals:
            signal_name = Path(path_signal).name
            if rel_path and path_signal in rel_path:
                score += 20.0
            elif path_signal in source_norm:
                score += 12.0
            elif signal_name and signal_name in source_norm:
                score += 8.0

        # Fallback module stems from test_<module>.py patterns.
        if module and module in fallback_modules:
            score += 8.0

        # AST symbol overlap with traceback/function call signals.
        symbol_overlap = len(symbol_signals.intersection(set(file_symbols)))
        score += symbol_overlap * 6.0

        scored.append((score, -vector_rank, doc))

    scored.sort(reverse=True)

    contexts = []
    added_sources = set()
    for _, _, doc in scored:
        if len(contexts) >= max_files:
            break

        source = doc.metadata.get("source", "")
        if source in added_sources:
            continue
        added_sources.add(source)

        if source and Path(source).exists():
            code_content = Path(source).read_text(encoding="utf-8")
        else:
            code_content = doc.page_content

        contexts.append({"file_path": source, "code_content": code_content})

    return contexts


if __name__ == "__main__":
    repo_root = (Path(__file__).resolve().parent.parent.parent / "cicd-benchmark").resolve()
    repo_path = str(repo_root)
    index_repository(repo_path)

    indexed_files = sorted(str(path) for path in (repo_root / "src").rglob("*.py"))
    print(f"Indexed Python files: {len(indexed_files)}")
    for file_path in indexed_files:
        print(file_path)

    demo_log = "\n".join(
        [
            "Traceback (most recent call last):",
            "  File tests/test_order_parser.py, line 3, in test_missing_items",
            "    assert get_total_price({'id': 1}) == 0",
            "  File src/order_parser.py, line 6, in get_total_price",
            "TypeError: 'NoneType' object is not iterable",
        ]
    )
    results = retrieve_contexts(demo_log, max_files=3)
    for item in results:
        print(item["file_path"])
