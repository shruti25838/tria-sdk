"""EXPERIMENTAL: build tria.InvocationRequest from a JSON-style dict.

Based on tria-sdk 3bb7a9f (tag week1-baseline-3bb7a9f). Week 2 fork experiment.
Stricter than the constructor in one place on purpose: action_ref must be a
string or null (the constructor accepts any value). The library is the final
validator for everything else.
"""
from tria import Capability, CapabilityRequirement, ConsentRequirement, InvocationRequest
from tria.errors import InputValidationError

SCHEMA_CONST = "tria.invocation-request/0.1"  # placeholder, matches the generator

REQUEST_KEYS = {
    "schema", "requested_by", "action", "target", "context_resources",
    "requirements", "consent_requirements", "request_id", "metadata", "action_ref",
}
CAP_REQ_KEYS = {"resource", "capability", "purpose", "satisfied_conditions"}
CONSENT_REQ_KEYS = {"actor", "scope", "purpose", "satisfied_conditions"}


def _object(value, where):
    if not isinstance(value, dict):
        raise InputValidationError(f"{where} must be a JSON object.")
    return value


def _no_unknown(data, allowed, where):
    extra = sorted(set(data) - allowed)
    if extra:
        raise InputValidationError(f"{where} has unknown fields: {extra}.")


def _list(value, where):
    if not isinstance(value, list):
        raise InputValidationError(f"{where} must be a JSON array.")
    return value


def capability_requirement_from_dict(data):
    data = _object(data, "capability requirement")
    _no_unknown(data, CAP_REQ_KEYS, "capability requirement")
    for key in ("resource", "capability"):
        if key not in data:
            raise InputValidationError(f"capability requirement is missing {key}.")
    cap = data["capability"]
    if not isinstance(cap, str) or cap not in {c.value for c in Capability}:
        raise InputValidationError("capability must be one of the Capability value strings.")
    return CapabilityRequirement(
        resource=data["resource"],
        capability=Capability(cap),
        purpose=data.get("purpose"),
        satisfied_conditions=tuple(_list(data.get("satisfied_conditions", []), "satisfied_conditions")),
    )


def consent_requirement_from_dict(data):
    data = _object(data, "consent requirement")
    _no_unknown(data, CONSENT_REQ_KEYS, "consent requirement")
    for key in ("actor", "scope"):
        if key not in data:
            raise InputValidationError(f"consent requirement is missing {key}.")
    return ConsentRequirement(
        actor=data["actor"],
        scope=data["scope"],
        purpose=data.get("purpose"),
        satisfied_conditions=tuple(_list(data.get("satisfied_conditions", []), "satisfied_conditions")),
    )


def invocation_request_from_dict(data):
    data = _object(data, "request")
    _no_unknown(data, REQUEST_KEYS, "request")
    if "schema" in data and data["schema"] != SCHEMA_CONST:
        raise InputValidationError(f"schema must be {SCHEMA_CONST!r} when present.")
    for key in ("requested_by", "action", "target"):
        if key not in data:
            raise InputValidationError(f"request is missing {key}.")
    action_ref = data.get("action_ref")
    if action_ref is not None and not isinstance(action_ref, str):
        raise InputValidationError("action_ref must be a string or null.")
    kwargs = dict(
        requested_by=data["requested_by"],
        action=data["action"],
        target=data["target"],
        context_resources=tuple(_list(data.get("context_resources", []), "context_resources")),
        requirements=tuple(capability_requirement_from_dict(r) for r in _list(data.get("requirements", []), "requirements")),
        consent_requirements=tuple(consent_requirement_from_dict(r) for r in _list(data.get("consent_requirements", []), "consent_requirements")),
        metadata=data.get("metadata", {}),
        action_ref=action_ref,
    )
    if "request_id" in data:
        kwargs["request_id"] = data["request_id"]  # omitted: the library generates one
    return InvocationRequest(**kwargs)
