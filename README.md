# Build Navigator - Document Analysis Prototype

Sequential four-agent pipeline for construction plan analysis using raw OpenAI SDK + function calling.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set `OPENAI_API_KEY` in `.env`.
Optional: set `TAVILY_API_KEY` for live web search results; otherwise the prototype uses mock fallback results.

## Ingest Knowledge Base

```bash
python vector_store/ingest.py
```

## Run

```bash
python main.py path/to/plans.pdf
```

Outputs a timestamped JSON report to `output/`.
