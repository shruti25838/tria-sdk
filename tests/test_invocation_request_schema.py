"""EXPERIMENTAL tests for the draft InvocationRequest input schema.

Based on tria-sdk 3bb7a9f (tag week1-baseline-3bb7a9f). Week 2 fork experiment.
"""
import json
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gen_invocation_request_schema as gen  # noqa: E402
from invocation_request_from_dict import invocation_request_from_dict  # noqa: E402
from tria import Capability, InvocationRequest  # noqa: E402
from tria.errors import InputValidationError, content_field, text_field  # noqa: E402

SCHEMA = gen.build()
VALIDATOR = Draft202012Validator(SCHEMA)
TEXT_V = Draft202012Validator(SCHEMA["$defs"]["text"])
ACTION_V = Draft202012Validator(SCHEMA["properties"]["action"])

BASE = {"requested_by": "a", "action": "do it", "target": "t"}

SAMPLES = [
    ("minimal", BASE, True),
    ("full", {**BASE, "requirements": [{"resource": "r", "capability": "READ", "purpose": "p"}],
              "consent_requirements": [{"actor": "a", "scope": "s", "satisfied_conditions": ["c"]}],
              "context_resources": ["claim:1"], "metadata": {"k": 1}, "request_id": "id-1",
              "action_ref": "ref"}, True),
    ("schema const right", {**BASE, "schema": gen.SCHEMA_CONST}, True),
    ("schema const wrong", {**BASE, "schema": "other/1"}, False),
    ("missing target", {"requested_by": "a", "action": "do it"}, False),
    ("unknown field", {**BASE, "extra": 1}, False),
    ("capability lowercase", {**BASE, "requirements": [{"resource": "r", "capability": "read"}]}, False),
    ("capability invalid", {**BASE, "requirements": [{"resource": "r", "capability": "NOPE"}]}, False),
    ("requirement missing capability", {**BASE, "requirements": [{"resource": "r"}]}, False),
    ("purpose null", {**BASE, "requirements": [{"resource": "r", "capability": "ACT", "purpose": None}]}, True),
    ("purpose edge space", {**BASE, "requirements": [{"resource": "r", "capability": "ACT", "purpose": " p"}]}, False),
    ("edge space", {**BASE, "requested_by": " a"}, False),
    ("trailing newline", {**BASE, "target": "t\n"}, False),
    ("empty string", {**BASE, "target": ""}, False),
    ("action spaces only", {**BASE, "action": "   "}, False),
    ("action with newline", {**BASE, "action": "do\nit"}, True),
    ("action_ref null", {**BASE, "action_ref": None}, True),
    ("action_ref number", {**BASE, "action_ref": 5}, False),
    ("metadata list", {**BASE, "metadata": [1]}, False),
    ("context_resources string", {**BASE, "context_resources": "abc"}, False),
]


def _accepts(fn, value):
    try:
        fn(value, "x")
        return True
    except InputValidationError:
        return False


def _from_dict_accepts(data):
    try:
        invocation_request_from_dict(data)
        return True
    except InputValidationError:
        return False


def test_saved_schema_matches_generator():
    saved = json.loads(gen.OUT.read_text(encoding="utf-8"))
    assert saved == gen.build(), "schema file is stale: rerun tools/gen_invocation_request_schema.py"


def test_schema_is_valid_draft_2020_12():
    Draft202012Validator.check_schema(SCHEMA)


def test_capability_enum_matches_library():
    enum = SCHEMA["$defs"]["capability_requirement"]["properties"]["capability"]["enum"]
    assert enum == [c.value for c in Capability]


@pytest.mark.parametrize("label,data,expected", SAMPLES, ids=[s[0] for s in SAMPLES])
def test_schema_and_helper_agree(label, data, expected):
    assert VALIDATOR.is_valid(data) == expected
    assert _from_dict_accepts(data) == expected


def test_text_pattern_agrees_with_text_field_for_every_bmp_code_point():
    mismatches = []
    for cp in range(0x10000):
        c = chr(cp)
        for s in (c, "x" + c, c + "x", "x" + c + "x"):
            if TEXT_V.is_valid(s) != _accepts(text_field, s):
                mismatches.append((hex(cp), s))
    assert not mismatches, f"{len(mismatches)} disagreements, first 10: {mismatches[:10]}"


def test_action_pattern_agrees_with_content_field_for_every_bmp_code_point():
    mismatches = []
    for cp in range(0x10000):
        c = chr(cp)
        for s in (c, " " + c + " ", "x" + c):
            if ACTION_V.is_valid(s) != _accepts(content_field, s):
                mismatches.append((hex(cp), s))
    assert not mismatches, f"{len(mismatches)} disagreements, first 10: {mismatches[:10]}"


def test_known_difference_action_ref_not_validated_by_library():
    """Documented finding: the constructor accepts a non-string action_ref.

    This pins current library behavior. If the library tightens it, this test
    fails on purpose, so update the finding. The schema and helper are stricter.
    """
    InvocationRequest("a", "do", "t", action_ref=5)  # does not raise today
    assert not VALIDATOR.is_valid({**BASE, "action_ref": 5})
    assert not _from_dict_accepts({**BASE, "action_ref": 5})
