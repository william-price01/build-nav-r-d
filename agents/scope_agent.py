from agents.base import BaseAgent


SCOPE_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "project_type": {"type": "string"},
        "scale": {"type": "string"},
        "trades_involved": {"type": "array", "items": {"type": "string"}},
        "building_type": {"type": "string"},
        "stories": {"type": "integer"},
        "general_notes_summary": {"type": "string"},
        "sheet_index": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sheet_number": {"type": "string"},
                    "discipline": {"type": "string"},
                    "title": {"type": "string"},
                },
                "required": ["sheet_number", "discipline", "title"],
                "additionalProperties": False,
            },
        },
        "assumptions": {"type": "string"},
    },
    "required": [
        "project_type",
        "scale",
        "trades_involved",
        "building_type",
        "stories",
        "general_notes_summary",
        "sheet_index",
        "assumptions",
    ],
    "additionalProperties": False,
}


class ScopeAgent(BaseAgent):
    pass
