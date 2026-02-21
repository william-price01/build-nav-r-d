from agents.base import BaseAgent


SPEC_ANALYST_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "cost_drivers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string"},
                    "location": {"type": "string"},
                    "why_it_matters": {"type": "string"},
                    "estimated_impact": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["item", "location", "why_it_matters", "estimated_impact"],
                "additionalProperties": False,
            },
        },
        "unusual_specs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string"},
                    "location": {"type": "string"},
                    "why_it_matters": {"type": "string"},
                    "typical_alternative": {"type": "string"},
                },
                "required": ["item", "location", "why_it_matters", "typical_alternative"],
                "additionalProperties": False,
            },
        },
        "material_callouts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "material": {"type": "string"},
                    "spec_reference": {"type": "string"},
                    "notes": {"type": "string"},
                },
                "required": ["material", "spec_reference", "notes"],
                "additionalProperties": False,
            },
        },
        "easy_misses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string"},
                    "location": {"type": "string"},
                    "consequence": {"type": "string"},
                },
                "required": ["item", "location", "consequence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["cost_drivers", "unusual_specs", "material_callouts", "easy_misses"],
    "additionalProperties": False,
}


class SpecAnalystAgent(BaseAgent):
    pass
