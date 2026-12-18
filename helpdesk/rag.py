"""Search the IT policies with Chroma."""
from pathlib import Path

import chromadb

POLICY_DIR = Path(__file__).parent.parent / "policies"


def chunk(text: str, size: int) -> list[str]:
    """Cut text into pieces of at most `size` words."""
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)]


def build_index(size: int):
    client = chromadb.EphemeralClient()
    index = client.get_or_create_collection(f"policies-{size}")
    for path in sorted(POLICY_DIR.glob("*.md")):
        pieces = chunk(path.read_text(encoding="utf-8"), size)
        index.upsert(
            ids=[f"{path.stem}-{n}" for n in range(len(pieces))],
            documents=pieces,
            metadatas=[{"source": path.name}] * len(pieces))
    return index


def search(index, question: str, k: int = 2) -> list[tuple[str, str]]:
    """Return the k closest pieces as (file name, text)."""
    found = index.query(query_texts=[question], n_results=k)
    return [(m["source"], d)
            for m, d in zip(found["metadatas"][0], found["documents"][0])]
