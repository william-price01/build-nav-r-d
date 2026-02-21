import json
import logging
from abc import ABC
from typing import Any, Dict, List

from openai import OpenAI

from config import Settings
from tools.hybrid_vector_search import HYBRID_VECTOR_SEARCH_TOOL_SCHEMA, HybridVectorSearchTool
from tools.web_search import WEB_SEARCH_TOOL_SCHEMA, WebSearchTool

logger = logging.getLogger(__name__)


REQUEST_VISION_TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "request_vision",
        "description": "Request to view plan document pages. Use this when you need to visually inspect the actual drawings — read sheet titles, check details, examine schedules, or verify information. Specify page numbers or request all pages.",
        "parameters": {
            "type": "object",
            "properties": {
                "pages": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "List of page numbers to view (1-indexed). Use an empty array to request all pages.",
                }
            },
            "required": ["pages"],
        },
    },
}


class BaseAgent(ABC):
    def __init__(
        self,
        name: str,
        system_prompt: str,
        output_schema: Dict[str, Any],
        client: OpenAI,
        settings: Settings,
        web_search_tool: WebSearchTool,
        hybrid_vector_tool: HybridVectorSearchTool,
    ):
        self.name = name
        self.system_prompt = system_prompt
        self.output_schema = output_schema
        self.client = client
        self.settings = settings
        self.web_search_tool = web_search_tool
        self.hybrid_vector_tool = hybrid_vector_tool
        self.tools = [REQUEST_VISION_TOOL_SCHEMA, WEB_SEARCH_TOOL_SCHEMA, HYBRID_VECTOR_SEARCH_TOOL_SCHEMA]

    def run(self, plan_images: List[str], upstream_context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Running %s", self.name)
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": (
                    "Analyze the construction plan set and return strictly valid JSON following the schema. "
                    "Use tools when needed. Upstream context from previous agents:\n"
                    f"{json.dumps(upstream_context, indent=2)}"
                ),
            },
        ]

        for i in range(self.settings.max_tool_iterations + 1):
            logger.debug("%s iteration=%d messages=%s", self.name, i + 1, json.dumps(messages)[:15000])

            try:
                response = self.client.chat.completions.create(
                    model=self.settings.openai_model,
                    messages=messages,
                    tools=self.tools,
                    tool_choice="auto",
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": f"{self.name.lower().replace(' ', '_')}_response",
                            "schema": self.output_schema,
                            "strict": True,
                        },
                    },
                )
            except Exception:
                logger.exception("%s LLM call failed", self.name)
                raise

            choice = response.choices[0]
            message = choice.message
            logger.debug("%s raw response=%s", self.name, message)

            tool_calls = message.tool_calls or []
            if not tool_calls:
                content = message.content or "{}"
                if isinstance(content, list):
                    content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
                return json.loads(content)

            messages.append({
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in tool_calls
                ],
            })

            for tc in tool_calls:
                tool_name = tc.function.name
                args = json.loads(tc.function.arguments or "{}")
                logger.debug("%s tool_call name=%s args=%s", self.name, tool_name, args)

                try:
                    tool_result = self._execute_tool(tool_name, args, plan_images)
                except Exception as exc:
                    logger.exception("Tool execution failed")
                    tool_result = {"error": str(exc), "tool": tool_name}

                injected_message = tool_result.pop("_injected_message", None) if isinstance(tool_result, dict) else None
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(tool_result),
                    }
                )
                if injected_message:
                    messages.append(injected_message)

        logger.warning("%s exceeded max tool iterations; forcing final response", self.name)
        messages.append(
            {
                "role": "user",
                "content": "Stop calling tools and return final JSON now.",
            }
        )
        final = self.client.chat.completions.create(
            model=self.settings.openai_model,
            messages=messages,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": f"{self.name.lower().replace(' ', '_')}_response_final",
                    "schema": self.output_schema,
                    "strict": True,
                },
            },
        )
        content = final.choices[0].message.content or "{}"
        return json.loads(content)

    def _execute_tool(self, name: str, args: Dict[str, Any], plan_images: List[str]) -> Dict[str, Any]:
        if name == "request_vision":
            return self._request_vision(args, plan_images)
        if name == "web_search":
            return self.web_search_tool.run(query=args["query"])
        if name == "hybrid_vector_search":
            top_k = int(args.get("top_k", 5))
            return self.hybrid_vector_tool.run(query=args["query"], top_k=top_k)
        raise ValueError(f"Unknown tool: {name}")

    def _request_vision(self, args: Dict[str, Any], plan_images: List[str]) -> Dict[str, Any]:
        pages = args.get("pages", [])
        if pages:
            selected = []
            for page in pages:
                if 1 <= page <= len(plan_images):
                    selected.append(page)
            page_indices = selected
        else:
            page_indices = list(range(1, len(plan_images) + 1))

        if not page_indices:
            return {"error": "No valid pages requested", "available_pages": len(plan_images)}

        image_blocks = []
        for page in page_indices:
            image_blocks.append(
                {
                    "type": "text",
                    "text": f"Plan page {page}",
                }
            )
            image_blocks.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{plan_images[page - 1]}",
                        "detail": "high",
                    },
                }
            )

        return {
            "status": "images_attached",
            "pages": page_indices,
            "_injected_message": {
                "role": "user",
                "content": image_blocks,
            },
        }
