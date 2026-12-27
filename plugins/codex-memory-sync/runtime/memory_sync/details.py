"""Validation and rendering of restart-ready project/task detail snapshots."""
from __future__ import annotations

import re
from typing import Any, Callable

from .storage import SyncError, json_bytes

DETAIL_FIELDS = ("goal", "current_state")
LIST_FIELDS = ("decisions", "next_actions", "blockers")
COVERAGE_VALUES = ("verified", "partial", "none", "unavailable")
ARTIFACT_KINDS = ("document", "repository", "workflow", "output", "reference", "other")
ARTIFACT_STATES = ("verified", "reported", "missing", "unknown")
MAX_DETAILS = 50
MAX_LOCATION = 2000
WINDOWS_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]")
URL_CREDENTIAL = re.compile(r"(?i)[?&](?:token|access_token|api_key|password|signature|sig|key|x-amz-signature)=")


def validate_details(raw: Any, text_field: Callable) -> dict:
    """Validate handoff facts and artifact metadata without inspecting their contents.

    Artifacts are references, not access grants, and are never executed or opened
    by the persistence layer. Unknown locations must stay explicitly unknown.
    """
    if not isinstance(raw, dict):
        raise SyncError("Project/task details must be an object")
    result = {field: text_field(raw.get(field), field) for field in DETAIL_FIELDS}
    for field in LIST_FIELDS:
        value = raw.get(field)
        if not isinstance(value, list) or len(value) > MAX_DETAILS:
            raise SyncError(f"Invalid details.{field} list")
        result[field] = list(dict.fromkeys(text_field(item, field, 3000) for item in value))
    coverage = raw.get("artifact_coverage")
    if coverage not in COVERAGE_VALUES:
        raise SyncError("Invalid artifact coverage")
    items = raw.get("artifacts")
    if not isinstance(items, list) or len(items) > MAX_DETAILS:
        raise SyncError("Invalid artifact list")
    artifacts = []
    for item in items:
        if not isinstance(item, dict):
            raise SyncError("Artifact must be an object")
        name = text_field(item.get("name"), "artifact name", 300)
        kind, status = item.get("kind"), item.get("status")
        if kind not in ARTIFACT_KINDS or status not in ARTIFACT_STATES:
            raise SyncError("Invalid artifact kind or status")
        location = item.get("location")
        if location is not None:
            location = text_field(location, "artifact location", MAX_LOCATION)
            if URL_CREDENTIAL.search(location):
                raise SyncError("Credential-bearing artifact URL is not eligible")
            if not (location.startswith(("https://", "library:/")) or WINDOWS_ABSOLUTE.match(location)
                    or location.startswith("/")):
                raise SyncError("Artifact location must be an absolute local path, Library path or HTTPS URL")
        elif status != "unknown":
            raise SyncError("Known artifact requires a precise location")
        version = item.get("version")
        if version is not None:
            version = text_field(version, "artifact version", 300)
        artifact = {"name": name, "kind": kind, "status": status,
                    "location": location, "version": version}
        if artifact not in artifacts:
            artifacts.append(artifact)
    if coverage == "verified" and (not artifacts or any(a["status"] != "verified" for a in artifacts)):
        raise SyncError("Verified coverage needs verified artifact references")
    if coverage == "none" and artifacts:
        raise SyncError("No-artifact coverage conflicts with artifact references")
    result["artifact_coverage"] = coverage
    result["artifacts"] = artifacts
    return result


def detail_fingerprint(detail: dict | None) -> str:
    """Different decisions or paths are real changes; formatting alone is not."""
    if detail is None:
        return ""
    normalized = {**detail}
    for key in DETAIL_FIELDS:
        normalized[key] = " ".join(detail[key].split())
    for key in LIST_FIELDS:
        normalized[key] = sorted(" ".join(item.split()) for item in detail[key])
    normalized["artifacts"] = sorted(detail["artifacts"], key=lambda x: json_bytes(x))
    return json_bytes(normalized).decode("utf-8")


def render_details(detail: dict, label: str) -> list[str]:
    """Render the complete handoff with explicit status and exact paths."""
    lines = [f"### {label}", "", f"**Goal:** {detail['goal']}", "",
             f"**Current state:** {detail['current_state']}", ""]
    for field, title in (("decisions", "Confirmed decisions"),
                         ("next_actions", "Next actions"), ("blockers", "Blockers / unknowns")):
        lines.extend([f"**{title}**", *[f"- {x}" for x in detail[field]]])
        if not detail[field]:
            lines.append("- None recorded.")
        lines.append("")
    lines.extend([f"**Artifact coverage:** {detail['artifact_coverage']}", ""])
    for artifact in detail["artifacts"]:
        location = artifact["location"] or "Unknown location; verify before use."
        version = artifact["version"] or "version not recorded"
        lines.extend([f"- {artifact['name']} ({artifact['kind']}; {artifact['status']}; {version})",
                      f"  - Location: {location}"])
    if not detail["artifacts"]:
        lines.append("- No artifact reference recorded.")
    lines.append("")
    return lines
