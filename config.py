import logging
import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv() -> None:
        return None

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_model: str = "gpt-5.1"
    embedding_model: str = "text-embedding-3-small"
    vector_index_path: str = "vector_store/index.npz"
    vector_metadata_path: str = "vector_store/index_meta.json"
    hybrid_semantic_weight: float = 0.7
    hybrid_keyword_weight: float = 0.3
    max_tool_iterations: int = 5
    pdf_dpi: int = 150
    log_level: str = "INFO"


def get_settings() -> Settings:
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is required. Set it in your environment or .env file.")

    return Settings(
        openai_api_key=api_key,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.1"),
        embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        vector_index_path=os.getenv("VECTOR_INDEX_PATH", "vector_store/index.npz"),
        vector_metadata_path=os.getenv("VECTOR_METADATA_PATH", "vector_store/index_meta.json"),
        hybrid_semantic_weight=float(os.getenv("HYBRID_SEMANTIC_WEIGHT", "0.7")),
        hybrid_keyword_weight=float(os.getenv("HYBRID_KEYWORD_WEIGHT", "0.3")),
        max_tool_iterations=int(os.getenv("MAX_TOOL_ITERATIONS", "5")),
        pdf_dpi=int(os.getenv("PDF_DPI", "150")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
