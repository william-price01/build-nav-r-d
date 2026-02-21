import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from openai import OpenAI

from agents.completeness_agent import COMPLETENESS_OUTPUT_SCHEMA, CompletenessAgent
from agents.rfi_agent import RFI_OUTPUT_SCHEMA, RFIAgent
from agents.scope_agent import SCOPE_OUTPUT_SCHEMA, ScopeAgent
from agents.spec_analyst_agent import SPEC_ANALYST_OUTPUT_SCHEMA, SpecAnalystAgent
from config import Settings
from document_processing.pdf_to_images import pdf_to_images
from tools.hybrid_vector_search import HybridVectorSearchTool
from tools.web_search import WebSearchTool
from vector_store.store import VectorStore

logger = logging.getLogger(__name__)


def _load_prompt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def _build_agents(
    client: OpenAI,
    settings: Settings,
    web_search_tool: WebSearchTool,
    hybrid_tool: HybridVectorSearchTool,
) -> List[Any]:
    return [
        ScopeAgent(
            name="Scope Agent",
            system_prompt=_load_prompt("prompts/scope_agent.md"),
            output_schema=SCOPE_OUTPUT_SCHEMA,
            client=client,
            settings=settings,
            web_search_tool=web_search_tool,
            hybrid_vector_tool=hybrid_tool,
        ),
        CompletenessAgent(
            name="Completeness Agent",
            system_prompt=_load_prompt("prompts/completeness_agent.md"),
            output_schema=COMPLETENESS_OUTPUT_SCHEMA,
            client=client,
            settings=settings,
            web_search_tool=web_search_tool,
            hybrid_vector_tool=hybrid_tool,
        ),
        SpecAnalystAgent(
            name="Spec Analyst Agent",
            system_prompt=_load_prompt("prompts/spec_analyst_agent.md"),
            output_schema=SPEC_ANALYST_OUTPUT_SCHEMA,
            client=client,
            settings=settings,
            web_search_tool=web_search_tool,
            hybrid_vector_tool=hybrid_tool,
        ),
        RFIAgent(
            name="RFI Agent",
            system_prompt=_load_prompt("prompts/rfi_agent.md"),
            output_schema=RFI_OUTPUT_SCHEMA,
            client=client,
            settings=settings,
            web_search_tool=web_search_tool,
            hybrid_vector_tool=hybrid_tool,
        ),
    ]


def run_pipeline(pdf_path: str, settings: Settings) -> Dict[str, Any]:
    logger.info("Converting PDF to images: %s", pdf_path)
    images = pdf_to_images(pdf_path, dpi=settings.pdf_dpi)
    logger.info("PDF converted. pages=%d", len(images))

    client = OpenAI(api_key=settings.openai_api_key)
    vector_store = VectorStore.load(
        client=client,
        embedding_model=settings.embedding_model,
        index_path=settings.vector_index_path,
        metadata_path=settings.vector_metadata_path,
    )
    web_search_tool = WebSearchTool()
    hybrid_tool = HybridVectorSearchTool(
        vector_store=vector_store,
        semantic_weight=settings.hybrid_semantic_weight,
        keyword_weight=settings.hybrid_keyword_weight,
    )

    agents = _build_agents(client, settings, web_search_tool, hybrid_tool)
    context: Dict[str, Any] = {}

    scope_result = agents[0].run(images, context)
    context["scope"] = scope_result

    completeness_result = agents[1].run(images, context)
    context["completeness"] = completeness_result

    spec_result = agents[2].run(images, context)
    context["spec_analysis"] = spec_result

    rfi_result = agents[3].run(images, context)
    context["rfis"] = rfi_result

    return context


def save_output(result: Dict[str, Any], output_dir: str = "output") -> str:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    ts = __import__("datetime").datetime.now().strftime("%Y-%m-%d_%H%M%S")
    path = Path(output_dir) / f"analysis_{ts}.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return str(path)
