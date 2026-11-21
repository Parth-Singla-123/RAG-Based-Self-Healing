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


def _extract_target_modules(error_log: str) -> list[str]:
    matches = re.findall(r"tests/test_([a-zA-Z0-9_]+)\.py", error_log)
    # Preserve order while removing duplicates.
    seen = set()
    ordered = []
    for module in matches:
        if module not in seen:
            seen.add(module)
            ordered.append(module)
    return ordered


def index_repository(repo_path: str):
    repo_root = _resolve_repo_path(repo_path)

    python_files = glob.glob(str(repo_root / "src" / "**" / "*.py"), recursive=True)
    if not python_files:
        raise ValueError(f"No Python source files found under: {repo_root / 'src'}")

    documents = []
    for file_path in python_files:
        with open(file_path, "r", encoding="utf-8") as file:
            content = file.read()

        metadata = {"source": file_path, "module": Path(file_path).stem}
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

    target_modules = _extract_target_modules(error_log)
    results = vector_store.similarity_search(error_log, k=12)
    if not results:
        return []

    by_module = {}
    for doc in results:
        source = doc.metadata.get("source", "")
        module = Path(source).stem if source else ""
        if module and module not in by_module:
            by_module[module] = doc

    selected_docs = []
    for module in target_modules:
        if module in by_module:
            selected_docs.append(by_module[module])
        if len(selected_docs) >= max_files:
            break

    if len(selected_docs) < max_files:
        for doc in results:
            if doc in selected_docs:
                continue
            selected_docs.append(doc)
            if len(selected_docs) >= max_files:
                break

    contexts = []
    added_sources = set()
    for doc in selected_docs:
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
    repo_path = str((Path(__file__).resolve().parent.parent.parent / "cicd-benchmark").resolve())
    index_repository(repo_path)
    demo_log = "\n".join(
        [
            "FAILED tests/test_calculator.py::test_add",
            "FAILED tests/test_db_connector.py::test_connect_to_db_accepts_localhost",
            "FAILED tests/test_order_parser.py::test_get_total_price_missing_items_returns_zero",
        ]
    )
    results = retrieve_contexts(demo_log, max_files=3)
    for item in results:
        print(item["file_path"])
