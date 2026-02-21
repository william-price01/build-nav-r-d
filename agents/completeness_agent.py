from agents.base import BaseAgent


COMPLETENESS_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_completeness": {"type": "string"},
        "missing_documents": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "document": {"type": "string"},
                    "expected_location": {"type": "string"},
                    "impact": {"type": "string"},
                    "severity": {"type": "string", "enum": ["blocker", "warning", "info"]},
                },
                "required": ["document", "expected_location", "impact", "severity"],
                "additionalProperties": False,
            },
        },
        "revision_issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "issue": {"type": "string"},
                    "impact": {"type": "string"},
                },
                "required": ["issue", "impact"],
                "additionalProperties": False,
            },
        },
        "spec_book_status": {"type": "string", "enum": ["present", "partial", "missing"]},
        "notes": {"type": "string"},
    },
    "required": [
        "overall_completeness",
        "missing_documents",
        "revision_issues",
        "spec_book_status",
        "notes",
    ],
    "additionalProperties": False,
}


class CompletenessAgent(BaseAgent):
    pass
