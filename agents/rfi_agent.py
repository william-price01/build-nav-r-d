from agents.base import BaseAgent


RFI_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "rfis": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rfi_number": {"type": "integer"},
                    "subject": {"type": "string"},
                    "description": {"type": "string"},
                    "source": {"type": "string"},
                    "addressed_to": {"type": "string"},
                    "priority": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low"],
                    },
                    "suggested_question": {"type": "string"},
                },
                "required": [
                    "rfi_number",
                    "subject",
                    "description",
                    "source",
                    "addressed_to",
                    "priority",
                    "suggested_question",
                ],
                "additionalProperties": False,
            },
        },
        "summary": {
            "type": "object",
            "properties": {
                "total_rfis": {"type": "integer"},
                "critical": {"type": "integer"},
                "high": {"type": "integer"},
                "medium": {"type": "integer"},
                "low": {"type": "integer"},
                "estimate_readiness": {"type": "string"},
            },
            "required": [
                "total_rfis",
                "critical",
                "high",
                "medium",
                "low",
                "estimate_readiness",
            ],
            "additionalProperties": False,
        },
    },
    "required": ["rfis", "summary"],
    "additionalProperties": False,
}


class RFIAgent(BaseAgent):
    pass
