"""EXPERIMENTAL: generate a draft JSON Schema for tria.InvocationRequest.

Based on tria-sdk 3bb7a9f (tag week1-baseline-3bb7a9f). Week 2 fork experiment.
The $id and the "schema" const are PLACEHOLDERS: naming belongs to the maintainer.

Patterns are built from str.isspace() and written with explicit \\uXXXX escapes,
never bare \\s, because Python and ECMA-262 disagree on some whitespace (U+0085),
and they end with (?![\\s\\S]) instead of $, because $ accepts a trailing newline.
"""
import json
from pathlib import Path

from tria import Capability

ID_PLACEHOLDER = "https://example.invalid/schemas/tria-invocation-request.v0.1.schema.json"
SCHEMA_CONST = "tria.invocation-request/0.1"  # placeholder name
OUT = Path(__file__).resolve().parents[1] / "schemas" / "tria-invocation-request.v0.1.schema.json"


def esc(cp: int) -> str:
    assert cp <= 0xFFFF, "only BMP code points are handled"
    return "\\u%04x" % cp


def ranges(cps):
    out, start, prev = [], None, None
    for cp in cps:
        if start is None:
            start = prev = cp
        elif cp == prev + 1:
            prev = cp
        else:
            out.append((start, prev))
            start = prev = cp
    if start is not None:
        out.append((start, prev))
    return out


def class_body(rs) -> str:
    return "".join(esc(a) if a == b else esc(a) + "-" + esc(b) for a, b in rs)


WS = class_body(ranges([cp for cp in range(0x110000) if chr(cp).isspace()]))
CONTROL = esc(0) + "-" + esc(0x1F)
NC = "[^" + CONTROL + "]"          # any character that is not a control character
NW = "[^" + CONTROL + WS + "]"     # not a control character and not whitespace
END = "(?![\\s\\S])"               # true end of string

# text_field: non-empty, no surrounding whitespace, no characters below code 32
TEXT_PATTERN = "^" + NW + "(?:" + NC + "*" + NW + ")?" + END
# content_field: at least one non-whitespace character; control characters allowed
CONTENT_PATTERN = "[^" + WS + "]"

TEXT = {"type": "string", "pattern": TEXT_PATTERN}
NULLABLE_TEXT = {"anyOf": [{"$ref": "#/$defs/text"}, {"type": "null"}]}
CONDITIONS = {"type": "array", "items": {"$ref": "#/$defs/text"}}


def build() -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": ID_PLACEHOLDER,
        "title": "TRIA Invocation Request (EXPERIMENTAL DRAFT)",
        "description": (
            "Draft wire form of tria.InvocationRequest, derived from the dataclass and "
            "the text_field/content_field validators. Not an authorization token and not "
            "an official TRIA schema. Identity in requested_by is declared, not proven."
        ),
        "type": "object",
        "additionalProperties": False,
        "required": ["requested_by", "action", "target"],
        "properties": {
            "schema": {"const": SCHEMA_CONST},
            "requested_by": {"$ref": "#/$defs/text"},
            "action": {"type": "string", "pattern": CONTENT_PATTERN},
            "target": {"$ref": "#/$defs/text"},
            "context_resources": {"type": "array", "items": {"$ref": "#/$defs/text"}},
            "requirements": {"type": "array", "items": {"$ref": "#/$defs/capability_requirement"}},
            "consent_requirements": {"type": "array", "items": {"$ref": "#/$defs/consent_requirement"}},
            "request_id": {"$ref": "#/$defs/text"},
            "metadata": {"type": "object"},
            "action_ref": {"type": ["string", "null"]},
        },
        "$defs": {
            "text": TEXT,
            "capability_requirement": {
                "type": "object",
                "additionalProperties": False,
                "required": ["resource", "capability"],
                "properties": {
                    "resource": {"$ref": "#/$defs/text"},
                    "capability": {"enum": [c.value for c in Capability]},
                    "purpose": NULLABLE_TEXT,
                    "satisfied_conditions": CONDITIONS,
                },
            },
            "consent_requirement": {
                "type": "object",
                "additionalProperties": False,
                "required": ["actor", "scope"],
                "properties": {
                    "actor": {"$ref": "#/$defs/text"},
                    "scope": {"$ref": "#/$defs/text"},
                    "purpose": NULLABLE_TEXT,
                    "satisfied_conditions": CONDITIONS,
                },
            },
        },
    }


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
    print("capabilities:", [c.value for c in Capability])
    print("text pattern length:", len(TEXT_PATTERN))
