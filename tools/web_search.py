import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


WEB_SEARCH_TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for current construction-related information such as material pricing, building code requirements, manufacturer specifications, or standard industry practices.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query. Be specific — include material names, code sections, or product identifiers.",
                }
            },
            "required": ["query"],
        },
    },
}


@dataclass
class WebSearchTool:
    api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))
    max_results: int = field(default_factory=lambda: int(os.getenv("TAVILY_MAX_RESULTS", "5")))

    def run(self, query: str) -> Dict[str, Any]:
        logger.debug("web_search query=%s", query)

        if self.api_key:
            tavily_result = self._run_tavily(query)
            if tavily_result is not None:
                return tavily_result

        return self._run_mock(query)

    def _run_tavily(self, query: str) -> Optional[Dict[str, Any]]:
        payload = {
            "api_key": self.api_key,
            "query": query,
            "search_depth": "advanced",
            "max_results": self.max_results,
            "topic": "general",
            "include_answer": False,
            "include_images": False,
            "include_raw_content": False,
        }

        request = Request(
            url="https://api.tavily.com/search",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload).encode("utf-8"),
        )

        try:
            with urlopen(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            logger.warning("Tavily web search failed; falling back to mock provider: %s", exc)
            return None

        results = []
        for item in data.get("results", []):
            results.append(
                {
                    "title": item.get("title", ""),
                    "snippet": item.get("content", ""),
                    "url": item.get("url", ""),
                    "score": item.get("score"),
                }
            )

        return {
            "query": query,
            "provider": "tavily",
            "results": results[: self.max_results],
        }

    def _run_mock(self, query: str) -> Dict[str, Any]:
        normalized = query.lower()

        canned: List[Dict[str, str]] = [
            {
                "title": "RSMeans-style baseline guidance",
                "snippet": "Use current regional labor/material multipliers; verify specialty products for lead times over 8-12 weeks.",
                "url": "https://example.com/estimating-baselines",
            },
            {
                "title": "ICC code navigation note",
                "snippet": "Confirm local jurisdiction amendments for energy, egress, and smoke/CO requirements before pricing assumptions.",
                "url": "https://example.com/code-amendments",
            },
        ]

        if "concrete" in normalized:
            canned.insert(
                0,
                {
                    "title": "Ready-mix pricing trend",
                    "snippet": "Higher strength mixes (5000 PSI+) commonly include premium due to cementitious content and admixtures.",
                    "url": "https://example.com/concrete-pricing",
                },
            )
        if "window" in normalized or "door" in normalized:
            canned.insert(
                0,
                {
                    "title": "Fenestration lead-time bulletin",
                    "snippet": "Custom window/door packages can carry extended lead times and should be confirmed before bid commitment.",
                    "url": "https://example.com/window-door-lead-times",
                },
            )

        return {
            "query": query,
            "provider": "mock",
            "results": canned[:5],
            "note": "TAVILY_API_KEY not configured or Tavily unavailable; returned mock results.",
        }
