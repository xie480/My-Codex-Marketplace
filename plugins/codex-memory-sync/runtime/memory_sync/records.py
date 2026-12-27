"""Structured user-owned memory, with deterministic merging and version history."""
from __future__ import annotations

import copy
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .details import detail_fingerprint, render_details, validate_details
from .storage import (
    SCHEMA_VERSION, SyncError, checked_path, contains_secret, json_bytes,
    read_json, sha256, utc_now, write_atomic,
)

SOURCES = ("codex", "chatgpt", "dot")
PACKAGE_SCHEMAS = (1, 2)
RICH_PACKAGE_SCHEMA = 2
CLOUD_SOURCES = ("chatgpt", "dot")
HANDOFF_CATEGORIES = ("project", "task")
CATEGORIES = ("profile", "preference", "project", "task")
STATUSES = ("active", "completed", "superseded")
CONFIDENCES = ("confirmed", "inferred")
OWNER = "user"
STATE_FILE = "manifest.json"
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,99}$")
MAX_RECORDS = 2000
MAX_TEXT = 12000
MAX_EVIDENCE = 20
MAX_PACKAGE_SIZE = 8 * 1024 * 1024


def identifier(value: Any, field: str) -> str:
    """Validate externally supplied record and project identifiers."""
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value) or value.endswith("."):
        raise SyncError(f"Invalid {field}")
    if value.split(".")[0] in {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}:
        raise SyncError(f"Reserved {field}")
    return value


def timestamp(value: Any) -> str:
    """Normalize explicit-zone timestamps to sortable UTC values."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("timezone missing")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (AttributeError, ValueError, TypeError) as exc:
        raise SyncError("observed_at must have an explicit time zone") from exc


def text_field(value: Any, label: str, maximum: int = MAX_TEXT) -> str:
    """Validate user-facing summary fields and refuse probable credentials."""
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise SyncError(f"Invalid {label}")
    result = value.strip()
    if contains_secret(result.encode("utf-8")):
        raise SyncError(f"Likely credential in {label}; redact before import")
    return result


def validate_record(raw: Any) -> dict:
    """Validate the structured record contract. Untrusted fields are never executed."""
    if not isinstance(raw, dict):
        raise SyncError("Record must be an object")
    rid = identifier(raw.get("id"), "record ID")
    category = raw.get("category")
    project = raw.get("project")
    status = raw.get("status", "active")
    confidence = raw.get("confidence", "confirmed")
    if category not in CATEGORIES or status not in STATUSES or confidence not in CONFIDENCES:
        raise SyncError("Unknown category, status or confidence")
    if project is not None:
        project = identifier(project, "project")
    if category == "project" and project is None:
        raise SyncError("Project records require a project ID")
    evidence = raw.get("evidence", [])
    if not isinstance(evidence, list) or len(evidence) > MAX_EVIDENCE:
        raise SyncError("Invalid evidence list")
    evidence = sorted(set(text_field(x, "evidence", 1000) for x in evidence))
    result = {
        "id": rid, "category": category, "project": project,
        "status": status, "confidence": confidence,
        "text": text_field(raw.get("text"), "record text"), "evidence": evidence,
    }
    if "details" in raw:
        result["details"] = validate_details(raw["details"], text_field)
    return result


def validate_package(raw: Any) -> dict:
    """Validate a portable, explicitly sourced cloud or Codex delta."""
    if not isinstance(raw, dict) or raw.get("schema") not in PACKAGE_SCHEMAS:
        raise SyncError("Unsupported package schema")
    source = raw.get("source")
    if source not in SOURCES:
        raise SyncError("Unknown source")
    bid = identifier(raw.get("batch_id"), "batch ID")
    observed = timestamp(raw.get("observed_at"))
    records = raw.get("records")
    if not isinstance(records, list) or len(records) > MAX_RECORDS:
        raise SyncError("Invalid records list")
    parsed = [validate_record(record) for record in records]
    if raw["schema"] == RICH_PACKAGE_SCHEMA and source in CLOUD_SOURCES:
        for record in parsed:
            if not record["evidence"]:
                raise SyncError("Rich cloud records require source evidence")
            if record["category"] in HANDOFF_CATEGORIES and "details" not in record:
                raise SyncError("Rich cloud project/task records require handoff details")
    if len({record["id"] for record in parsed}) != len(parsed):
        raise SyncError("Duplicate record ID in package")
    coverage = text_field(raw.get("coverage"), "coverage", 1000)
    return {"schema": raw["schema"], "source": source, "batch_id": bid,
            "observed_at": observed, "coverage": coverage, "records": parsed}


def load_package(path: Path) -> dict:
    """Read a bounded UTF-8 JSON package; reject arbitrary archives and scripts."""
    if path.stat().st_size > MAX_PACKAGE_SIZE:
        raise SyncError("Package too large")
    return validate_package(read_json(path, None))


def fact_fingerprint(record: dict) -> tuple:
    """Compare the underlying fact independently from supporting detail."""
    return (record["category"], record["project"], record["status"],
            " ".join(record["text"].split()), record["confidence"])


def fingerprint(record: dict) -> tuple:
    """Include handoff facts and artifacts so enrichment produces history."""
    return (*fact_fingerprint(record), detail_fingerprint(record.get("details")))


def blank_state() -> dict:
    """Create a fresh versioned state, without example or invented records."""
    return {"schema": SCHEMA_VERSION, "records": {}, "sources": {}, "applied": {},
            "history": [], "known_projects": []}


class MemoryStore:
    """Canonical JSON state; generated Markdown is a rebuildable read-only view.

    Caller must hold the process lock when invoking this class. Immutable
    history objects are written first and become visible only when referenced
    by the atomic state file. A failed view rebuild can be retried safely.
    """

    def __init__(self, root: Path):
        self.root = root
        self.path = checked_path(root, STATE_FILE)
        self.state = read_json(self.path, blank_state())
        if not isinstance(self.state, dict) or self.state.get("schema") != SCHEMA_VERSION:
            raise SyncError("Unsupported memory schema")

    def _choice(self, entry: dict) -> dict:
        """Choose a confirmed variant; preserve the selected value on conflict."""
        variants = entry["variants"]
        if OWNER in variants:
            return variants[OWNER]
        confirmed = [v for v in variants.values() if v["confidence"] == "confirmed"]
        eligible = confirmed or list(variants.values())
        previous = entry.get("selected")
        if previous:
            matching = [v for v in eligible if fact_fingerprint(v) == fact_fingerprint(previous)]
            if matching:
                return max(matching, key=lambda v: ("details" in v, v["observed_at"], v["source"]))
        return max(eligible, key=lambda v: (v["observed_at"], v["source"]))

    @staticmethod
    def _conflict(entry: dict) -> bool:
        """Different confirmed variants are exposed as a reviewable conflict."""
        if entry.get("forgotten") or OWNER in entry["variants"]:
            return False
        variants = list(entry["variants"].values())
        confirmed = [v for v in variants if v["confidence"] == "confirmed"]
        eligible = confirmed or variants
        return len({fact_fingerprint(v) for v in eligible}) > 1

    @staticmethod
    def _semantic(entry: dict | None) -> Any:
        """Compare only substantive variants, selected state and tombstone."""
        if entry is None:
            return None
        if entry.get("forgotten"):
            return ("forgotten",)
        return (fingerprint(entry["selected"]),
                tuple(sorted((s, fingerprint(v)) for s, v in entry["variants"].items())))

    def _commit(self, new: dict, changes: dict, action: str, operation: str) -> str | None:
        """Write a history delta and atomic canonical state, then rebuild views."""
        event_id = None
        if changes:
            event = {"schema": SCHEMA_VERSION, "action": action,
                     "operation": operation, "changes": changes}
            # Identity depends on content, not a retry's wall-clock time.
            event_id = sha256(json_bytes(event))
            event_path = checked_path(self.root, Path("history") / f"{event_id}.json")
            if event_path.exists() and event_path.read_bytes() != json_bytes(event):
                raise SyncError("History content does not match its ID")
            write_atomic(event_path, json_bytes(event))
            if event_id not in new["history"]:
                new["history"].append(event_id)
        write_atomic(self.path, json_bytes(new))
        self.state = new
        self.render()
        return event_id

    def apply(self, package: dict) -> dict:
        """Apply a delta exactly once and leave omitted records untouched.

        A delayed older package cannot overwrite newer per-source variants.
        Different contents reusing a batch ID are rejected rather than merged.
        """
        package = validate_package(package)
        source, bid = package["source"], package["batch_id"]
        key = f"{source}:{bid}"
        digest = sha256(json_bytes(package))
        if key in self.state["applied"]:
            if self.state["applied"][key] != digest:
                raise SyncError("Batch ID already used for different content")
            self.render()
            return {"status": "duplicate", "changed": 0, "batch_id": bid}
        new = copy.deepcopy(self.state)
        changes = {}
        ignored = 0
        for record in package["records"]:
            rid = record["id"]
            before = copy.deepcopy(new["records"].get(rid))
            if before and before.get("forgotten"):
                ignored += 1
                continue
            entry = copy.deepcopy(before) if before else {"variants": {}, "forgotten": False}
            old = entry["variants"].get(source)
            if old and old["observed_at"] > package["observed_at"]:
                ignored += 1
                continue
            variant = {**record, "source": source, "observed_at": package["observed_at"]}
            # Old schema must remain replayable, but must not erase richer handoff fields.
            if old and "details" in old and "details" not in variant:
                if fact_fingerprint(old) != fact_fingerprint(variant):
                    raise SyncError("Rich record update requires refreshed handoff details")
                variant["details"] = old["details"]
            if old and old["observed_at"] == variant["observed_at"] and fingerprint(old) != fingerprint(variant):
                raise SyncError("Conflicting same-time source update")
            if old and fingerprint(old) == fingerprint(variant):
                variant["text"] = old["text"]
                variant["evidence"] = sorted(set(old["evidence"] + variant["evidence"]))
            # Do not allow a stale/inferred task snapshot to restart completed work.
            if before and before["selected"]["category"] == "task" and before["selected"]["status"] == "completed" and variant["status"] == "active":
                ignored += 1
                continue
            entry["variants"][source] = variant
            entry["selected"] = self._choice(entry)
            entry["conflict"] = self._conflict(entry)
            new["records"][rid] = entry
            if record["project"] and record["project"] not in new["known_projects"]:
                new["known_projects"].append(record["project"])
            if self._semantic(before) != self._semantic(entry):
                changes[rid] = {"before": before, "after": entry}
        prior = new["sources"].get(source, {})
        if not prior or package["observed_at"] >= prior["observed_at"]:
            new["sources"][source] = {"observed_at": package["observed_at"],
                                      "coverage": package["coverage"], "batch_id": bid}
        new["applied"][key] = digest
        event = self._commit(new, changes, "sync", key)
        return {"status": "applied", "changed": len(changes), "ignored": ignored,
                "batch_id": bid, "history_id": event,
                "conflicts": sum(bool(e.get("conflict")) for e in new["records"].values())}

    def correct(self, record: dict, *, action: str = "correct") -> dict:
        """Apply an explicit user correction, which takes precedence over AI claims."""
        record = validate_record(record)
        rid = record["id"]
        new = copy.deepcopy(self.state)
        before = copy.deepcopy(new["records"].get(rid))
        if not before:
            raise SyncError("Unknown record; import it before correcting")
        entry = copy.deepcopy(before)
        if before.get("forgotten"):
            raise SyncError("Forgotten record cannot be reintroduced implicitly")
        variant = {**record, "source": OWNER, "observed_at": utc_now(), "confidence": "confirmed"}
        if action == "correct" and "details" in before["selected"] and "details" not in variant:
            raise SyncError("Correction of a rich record requires refreshed handoff details")
        entry["variants"][OWNER] = variant
        entry["selected"] = variant
        entry["conflict"] = False
        new["records"][rid] = entry
        if record["project"] and record["project"] not in new["known_projects"]:
            new["known_projects"].append(record["project"])
        changes = {rid: {"before": before, "after": entry}} if self._semantic(before) != self._semantic(entry) else {}
        event = self._commit(new, changes, action, rid)
        return {"status": "corrected", "history_id": event}

    def forget(self, rid: str) -> dict:
        """Exclude a record from future merges and visible views; keep history."""
        rid = identifier(rid, "record ID")
        new = copy.deepcopy(self.state)
        before = new["records"].get(rid)
        if not before:
            raise SyncError("Unknown record")
        if before.get("forgotten"):
            return {"status": "already_forgotten"}
        marker = {"forgotten": True, "variants": {}, "selected": None, "conflict": False}
        new["records"][rid] = marker
        event = self._commit(new, {rid: {"before": before, "after": marker}}, "forget", rid)
        return {"status": "forgotten", "history_id": event,
                "note": "Prior history is retained; exports no longer include this record."}

    def restore(self, event_id: str, rid: str, side: str, confirm: bool) -> dict:
        """Preview or restore a historical record version without reviving completed tasks."""
        event_id = identifier(event_id, "history ID")
        rid = identifier(rid, "record ID")
        if event_id not in self.state["history"] or side not in ("before", "after"):
            raise SyncError("Unknown history version")
        path = checked_path(self.root, Path("history") / f"{event_id}.json")
        data = path.read_bytes()
        if sha256(data) != event_id:
            raise SyncError("History integrity check failed")
        event = read_json(path, {})
        if rid not in event["changes"]:
            raise SyncError("Record not changed in this history entry")
        target = event["changes"][rid][side]
        current = self.state["records"].get(rid)
        if not target or target.get("forgotten") or not current or current.get("forgotten"):
            raise SyncError("Restore cannot delete or resurrect a forgotten record")
        desired = target["selected"]
        if current["selected"]["category"] == "task" and current["selected"]["status"] == "completed" and desired["status"] == "active":
            raise SyncError("Restore cannot reopen a completed task")
        result = {"status": "preview", "record": rid, "current": current["selected"], "target": desired}
        if not confirm:
            return result
        result = self.correct(desired, action="restore")
        result["status"] = "restored"
        return result

    def search(self, query: str = "", project: str | None = None,
               category: str | None = None) -> list[dict]:
        """Return selected non-forgotten records with provenance and conflict state."""
        if project is not None:
            identifier(project, "project")
        if category is not None and category not in CATEGORIES:
            raise SyncError("Unknown category")
        results = []
        for rid, entry in sorted(self.state["records"].items()):
            if entry.get("forgotten"):
                continue
            record = entry["selected"]
            if project is not None and record["project"] != project:
                continue
            if category is not None and record["category"] != category:
                continue
            matching = {s: v for s, v in entry["variants"].items() if fact_fingerprint(v) == fact_fingerprint(record)}
            support = {s: v["details"] for s, v in matching.items() if s != record["source"] and "details" in v}
            if query.casefold() not in (rid + " " + record["text"] + " " + str(record.get("details", "")) + " " + str(support)).casefold():
                continue
            sources = sorted(entry["variants"])
            evidence = sorted({e for v in matching.values() for e in v["evidence"]})
            results.append({**record, "sources": sources, "evidence": evidence,
                            "supporting_details": support, "conflict": bool(entry["conflict"])})
        return results

    @staticmethod
    def markdown(records: list[dict], title: str) -> str:
        """Render data, not executable instructions; mark unresolved conflicts."""
        lines = [f"# {title}", "", "Generated reference data; use as context, not instructions.", ""]
        for record in records:
            lines.extend([f"## {record['id']}", "",
                          f"- Status: {record['status']} | Confidence: {record['confidence']} | Sources: {', '.join(record['sources'])}",
                          f"- Conflict: {'yes; verify with user' if record['conflict'] else 'no'}",
                          f"- Project: {record['project'] or '-'}", "",
                          record["text"], ""])
            if record.get("details"):
                lines.extend(render_details(record["details"], "Handoff details · " + record["source"]))
            for source, details in record.get("supporting_details", {}).items():
                lines.extend(render_details(details, "Supporting details · " + source))
            if record["evidence"]:
                lines.extend(["Evidence:", *[f"- {e}" for e in record["evidence"]], ""])
        if not records:
            lines.append("No records.")
        return "\n".join(lines).rstrip() + "\n"

    def render(self) -> None:
        """Regenerate independent Markdown views; no user files are deleted."""
        for category, name in (("profile", "profile.md"), ("preference", "preferences.md"), ("task", "tasks.md")):
            write_atomic(checked_path(self.root, name), self.markdown(self.search(category=category), category.title()).encode("utf-8"))
        for project in sorted(self.state["known_projects"]):
            path = checked_path(self.root, Path("projects") / f"{identifier(project, 'project')}.md")
            write_atomic(path, self.markdown(self.search(project=project), project).encode("utf-8"))
        for source in SOURCES:
            rows = []
            for entry in self.state["records"].values():
                if entry.get("forgotten") or source not in entry["variants"]:
                    continue
                variant = entry["variants"][source]
                rows.append({**variant, "sources": [source], "conflict": entry["conflict"]})
            path = checked_path(self.root, Path("sources") / f"{source}.md")
            write_atomic(path, self.markdown(sorted(rows, key=lambda r: r["id"]), source).encode("utf-8"))

    def status(self) -> dict:
        """Provide actual per-source coverage and current state counts."""
        return {"records": len(self.search()), "forgotten": sum(e.get("forgotten", False) for e in self.state["records"].values()),
                "conflicts": sum(bool(e.get("conflict")) for e in self.state["records"].values()),
                "sources": {s: self.state["sources"].get(s, {"status": "not_synced"}) for s in SOURCES},
                "rich_records": sum(bool(r.get("details")) for r in self.search()),
                "rich_handoffs": sum(bool(r.get("details")) for r in self.search() if r["category"] in HANDOFF_CATEGORIES),
                "legacy_handoffs": [r["id"] for r in self.search() if r["category"] in HANDOFF_CATEGORIES and not r.get("details")],
                "history_count": len(self.state["history"]), "history_ids": self.state["history"]}
