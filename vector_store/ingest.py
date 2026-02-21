import json
import logging
from pathlib import Path
from typing import Dict, List

import numpy as np
from openai import OpenAI

from config import get_settings, setup_logging

logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size_words: int = 350, overlap_words: int = 35) -> List[str]:
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size_words, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = max(end - overlap_words, 0)
    return chunks


def load_knowledge_docs(knowledge_dir: Path) -> List[Dict[str, str]]:
    docs = []
    for path in sorted(knowledge_dir.glob("*")):
        if path.suffix.lower() not in {".md", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8")
        docs.append({"source": path.name, "text": text})
    return docs


def ingest() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    client = OpenAI(api_key=settings.openai_api_key)
    knowledge_dir = Path("knowledge")

    if not knowledge_dir.exists():
        raise FileNotFoundError("knowledge directory not found")

    docs = load_knowledge_docs(knowledge_dir)
    if not docs:
        raise ValueError("No .md/.txt files found in knowledge directory")

    all_chunks = []
    for doc in docs:
        chunks = chunk_text(doc["text"])
        for idx, chunk in enumerate(chunks):
            all_chunks.append(
                {
                    "text": chunk,
                    "source": doc["source"],
                    "chunk_index": idx,
                }
            )

    logger.info("Embedding %d chunks from %d documents", len(all_chunks), len(docs))

    vectors = []
    for i, chunk in enumerate(all_chunks, start=1):
        resp = client.embeddings.create(model=settings.embedding_model, input=chunk["text"])
        vectors.append(resp.data[0].embedding)
        if i % 20 == 0:
            logger.info("Embedded %d/%d chunks", i, len(all_chunks))

    embeddings = np.array(vectors, dtype=np.float32)
    Path(settings.vector_index_path).parent.mkdir(parents=True, exist_ok=True)

    np.savez_compressed(settings.vector_index_path, embeddings=embeddings)
    with open(settings.vector_metadata_path, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, indent=2)

    logger.info("Wrote index: %s", settings.vector_index_path)
    logger.info("Wrote metadata: %s", settings.vector_metadata_path)


if __name__ == "__main__":
    ingest()
