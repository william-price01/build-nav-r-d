import logging
from dataclasses import dataclass
from typing import Any, Dict

from vector_store.store import VectorStore

logger = logging.getLogger(__name__)


HYBRID_VECTOR_SEARCH_TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "hybrid_vector_search",
        "description": "Search the construction knowledge base for estimating best practices, checklists, standards, and domain-specific guidance. Uses both keyword matching and semantic similarity.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to search for. Use specific construction terms.",
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of results to return. Default 5.",
                    "default": 5,
                },
            },
            "required": ["query"],
        },
    },
}


@dataclass
class HybridVectorSearchTool:
    vector_store: VectorStore
    semantic_weight: float = 0.7
    keyword_weight: float = 0.3

    def run(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        logger.debug("hybrid_vector_search query=%s top_k=%s", query, top_k)
        results = self.vector_store.hybrid_search(
            query=query,
            top_k=top_k,
            semantic_weight=self.semantic_weight,
            keyword_weight=self.keyword_weight,
        )
        return {"query": query, "top_k": top_k, "results": results}
