#!/usr/bin/env python3
"""Engineering registry as data: import, validate and count it.

The registry under harness/engineering holds proposed rules, metrics, robot
profile parameters, skills and missions, the imported existing standard and a
crosswalk. It is data only: nothing in it is armed, enforced, scheduled or
installed, and every record carries registry_status PROPOSED and enforcement
unarmed. decisions.yaml stays the only register of approved values; a profile
parameter whose value is approved or decided points to a decisions.yaml entry
(value_ref) instead of copying the value.

Subcommands:
  import PACKAGE OUT --redactions FILE [--date YYYY-MM-DD] [--check]
      Convert a review package (MANIFEST.sha256 verified first) into OUT.
      --redactions is a private YAML file with person-name replacements; it is
      never committed. Generic rules (local paths, Drive IDs and links, e-mail,
      phone, credentials) are built in. --check regenerates into a temporary
      directory and fails when OUT differs byte for byte.
  validate DIR [--decisions FILE] [--deny-list FILE] [--json FILE]
      JSON Schema validation of every record, unique IDs, references and
      crosswalk rows resolve, no record armed or approved, counts declared in
      each file match, public-hygiene scan of every file.
  counts DIR [--json FILE]
      Print the record counts.

The tool holds no robot constants: robot names, variants and values come from
the profile files. Exit status: 0 clean, 1 findings, 2 usage or precondition
error.
"""
import argparse
import copy
import csv
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
from collections import Counter, OrderedDict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

SCHEMA_VERSION = 1
KINDS = ("rules", "metrics", "profile", "skills", "missions", "areas")
SUBDIRS = ("rules", "metrics", "profile", "skills_missions")
ITEM_SCHEMA = {
    "rules": "engineering_rule.schema.json",
    "metrics": "metric.schema.json",
    "profile": "robot_profile_parameter.schema.json",
    "skills": "skill.schema.json",
    "missions": "mission.schema.json",
    "areas": "area.schema.json",
}
FILE_SCHEMA = "registry_file.schema.json"
CROSSWALK = "crosswalk.csv"
CROSSWALK_FIELDS = ["source_kind", "source_id", "relation", "target_kind", "target_id", "origin", "text", "note"]
STATUS_TEXT = "PROPOSED. Data only: nothing in this file is armed, enforced, scheduled or installed."

# ID namespaces. Registry kinds must resolve; external kinds are recorded but live elsewhere.
ID_KINDS = [
    ("rule", r"ENG-[A-Z]{2,5}-[0-9]{3}|Q[0-9]{2}-[0-9]{1,2}|(?:FW|NAV|HW|UI|SIM|CI)-[0-9]{2}"),
    ("metric", r"K[0-9]{2,3}"),
    ("profile", r"RP-[A-Z]{2,5}-[0-9]{3}"),
    ("skill", r"SK-[A-Z]{2,5}-[0-9]{2}"),
    ("mission", r"MS-[A-Z]{2,5}-[0-9]{2}"),
    ("external_backlog", r"IMP-[A-Z]{2,5}-[0-9]{1,3}"),
    ("external_open_question", r"OQ-[A-Z]{2,5}-[0-9]{1,3}"),
]
REGISTRY_KINDS = {"rule", "metric", "profile", "skill", "mission"}
ID_RX = re.compile(r"(?<![\w-])(?:" + "|".join(f"(?:{p})" for _, p in ID_KINDS) + r")(?![\w-])")
ID_KIND_RX = [(k, re.compile(rf"^(?:{p})$")) for k, p in ID_KINDS]


def id_kind(value):
    for kind, rx in ID_KIND_RX:
        if rx.match(value):
            return kind
    return None


# ---------------------------------------------------------------- loading


class UniqueKeyLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
    """SafeLoader that rejects duplicate mapping keys."""


def _unique_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"duplicate key {key!r}", key_node.start_mark)
        seen.add(key)
    return loader.construct_mapping(node, deep=deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.load(fh, Loader=UniqueKeyLoader)  # noqa: S506 - SafeLoader subclass


class _Dumper(yaml.SafeDumper):
    """No line folding; multi-line text as literal blocks. Every scalar line is then a whole
    YAML line, so a decision-allow marker can sit on the line directly above it."""


def _str(dumper, value):
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style="|" if "\n" in value else None)


_Dumper.add_representer(str, _str)


def dump_yaml(data):
    return yaml.dump(data, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=1_000_000,
                     default_flow_style=False)


ALLOW_REASON = "imported review evidence quoting a historical, disputed or proposed value; not a current value"


def mark_decision_quotes(out, rels, decisions_path, repository=None):
    """Put a decision-allow marker above each imported line that quotes a value the register
    contradicts. The text itself is evidence and is not changed. Returns the markers."""
    import check_decisions as cd

    decisions = cd.load_decisions(decisions_path)
    findings, _ = cd.scan(out, decisions, repository, rels)
    by_file = {}
    for f in findings:
        by_file.setdefault(f["file"], set()).add((f["line"], f["id"]))
    markers = []
    for rel, hits in sorted(by_file.items()):
        path = Path(out) / rel
        lines = path.read_text(encoding="utf-8").split("\n")
        for number, did in sorted(hits, reverse=True):
            line = lines[number - 1]
            indent = line[:len(line) - len(line.lstrip())]
            lines.insert(number - 1, f"{indent}# decision-allow: {did} {ALLOW_REASON}")
            markers.append((rel, did))
        text = "\n".join(lines)
        if yaml.safe_load(text) is None:
            raise RuntimeError(f"{rel}: marker insertion broke the file")
        path.write_text(text, encoding="utf-8")
    return sorted(markers)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- redaction


def builtin_redactions():
    """Generic public-hygiene replacements; no project or person data."""
    import check_public_extract as pe

    return [
        ("local_path", re.compile(r"(?<![\w.])/home/[^\s'\"`,;)\]]+"), "[private workspace path]"),
        ("drive_id", re.compile(r"((?:Drive (?:file|folder|document)|Google (?:Doc|Sheet|Slides?))\s+)"
                                r"1[A-Za-z0-9_-]{8,}(?:\.\.\.)?"), r"\1[ID withheld, private source]"),
        ("internal_link", pe.RULES["google-drive-link"], "[internal link withheld]"),
        ("email", pe.RULES["email"], "[contact withheld]"),
        ("phone", pe.RULES["phone"], "[contact withheld]"),
        ("credential", pe.RULES["credential"], "[credential withheld]"),
    ]


class Redactor:
    def __init__(self, private_rules):
        self.rules = builtin_redactions() + private_rules
        self.counts = Counter()

    def text(self, value):
        for category, rx, replacement in self.rules:
            value, n = rx.subn(replacement, value)
            if n:
                self.counts[category] += n
        return value

    def tree(self, value):
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.tree(v) for v in value]
        if isinstance(value, dict):
            return {k: self.tree(v) for k, v in value.items()}
        return value


def load_private_redactions(path):
    data = load_yaml(path) or {}
    rules = []
    for i, entry in enumerate(data.get("replace") or []):
        if not isinstance(entry, dict) or not {"pattern", "replacement", "category"} <= set(entry):
            raise ValueError(f"replace[{i}] needs pattern, replacement and category")
        rules.append((entry["category"], re.compile(entry["pattern"]), entry["replacement"]))
    return rules


def load_deny_list(path):
    if not path:
        return []
    data = load_yaml(path) or {}
    return [re.compile(p) for p in data.get("deny") or []]


# ---------------------------------------------------------------- import


def verify_manifest(package):
    """Return (checked, mismatches, unlisted) for MANIFEST.sha256 of the package."""
    manifest = package / "MANIFEST.sha256"
    if not manifest.is_file():
        raise FileNotFoundError(f"{manifest} not found")
    listed, mismatches = set(), []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(None, 1)
        name = name.strip().lstrip("*")
        listed.add(name)
        path = package / name
        if not path.is_file() or sha256(path) != digest:
            mismatches.append(name)
    present = {p.relative_to(package).as_posix() for p in package.rglob("*") if p.is_file()}
    unlisted = sorted(present - listed - {"MANIFEST.sha256"})
    return len(listed), mismatches, unlisted


def with_fields(record, after, fields):
    """Copy record, inserting fields after key `after` (at the end if absent)."""
    out, placed = OrderedDict(), False
    for k, v in record.items():
        out[k] = v
        if k == after:
            out.update(fields)
            placed = True
    if not placed:
        out.update(fields)
    return dict(out)


REGISTRY_FIELDS = {"registry_status": "PROPOSED", "enforcement": "unarmed"}
DECISIONS_ID_RX = re.compile(r"decisions\.yaml\s+([A-Z][A-Z0-9-]+)")


def profile_record(rec, decision_ids):
    """Approved or decided values point to decisions.yaml; they are not copied."""
    rec = with_fields(rec, "quarantined", REGISTRY_FIELDS)
    if rec.get("approval_status") not in ("APPROVED", "DECIDED_NOT_SYNCED"):
        return rec, None
    entry = None
    m = DECISIONS_ID_RX.search(rec.get("approval_ref") or "")
    if m and m.group(1) in decision_ids:
        entry = m.group(1)
    elif rec.get("register_entry") in decision_ids:
        entry = rec["register_entry"]
    rec["value"] = None
    if entry:
        rec = with_fields(rec, "value", {"value_ref": f"decisions.yaml#{entry}"})
    if rec["approval_status"] == "DECIDED_NOT_SYNCED" or not entry:
        reason = ("decided value not copied: decisions.yaml is the only register of approved values; the decision "
                  "is cited in approval_ref and enters decisions.yaml through a contract change request")
        if rec["approval_status"] == "APPROVED":
            reason = ("approved value not copied: it is approved in the source named in approval_ref, which is not "
                      "decisions.yaml; it enters decisions.yaml through a contract change request")
        rec = with_fields(rec, "value_ref" if entry else "value", {"value_withheld": reason})
    return rec, entry


def patch_schemas(package):
    """Package item schemas plus the registry fields; new schemas for files, skills, missions, areas."""
    out = {}
    registry_props = {
        "registry_status": {"const": "PROPOSED", "description": "Every registry record is a proposal until its owner approves it."},
        "enforcement": {"enum": ["unarmed", "armed"],
                        "description": "unarmed: nothing evaluates this record as a gate. armed is refused by "
                                       "tools/engineering_registry.py validate until the owner arms it in a reviewed PR."},
    }
    note = ("Imported from the Steward 2.0 review package (harness/engineering/SOURCE.md); patched by "
            "tools/engineering_registry.py import: registry_status and enforcement added")
    for name in ("engineering_rule.schema.json", "metric.schema.json", "robot_profile_parameter.schema.json"):
        schema = json.loads((package / "schemas" / name).read_text(encoding="utf-8"))
        schema["$comment"] = note
        schema["properties"].update(copy.deepcopy(registry_props))
        schema["required"] = schema["required"] + ["registry_status", "enforcement"]
        if name == "robot_profile_parameter.schema.json":
            schema["$comment"] += ("; value_ref and value_withheld added; applicability is a free variant name, "
                                   "checked against the variants the profile file declares")
            schema["properties"]["applicability"]["items"] = {"type": "string", "pattern": "^[a-z0-9_]+$"}
            schema["properties"]["value_ref"] = {
                "type": "string", "pattern": "^decisions\\.yaml#[A-Z0-9][A-Z0-9-]*$",
                "description": "The decisions.yaml entry that holds the approved value."}
            schema["properties"]["value_withheld"] = {"type": "string", "minLength": 10}
            schema["allOf"].append({
                "if": {"properties": {"approval_status": {"enum": ["APPROVED", "DECIDED_NOT_SYNCED"]}}},
                "then": {"properties": {"value": {"const": None}},
                         "anyOf": [{"required": ["value_ref"]}, {"required": ["value_withheld"]}]},
            })
        out[name] = schema
    source = {"type": "object", "required": ["ref", "revision", "location"], "additionalProperties": False,
              "properties": {"ref": {"type": "string", "minLength": 3}, "revision": {"type": "string", "minLength": 1},
                             "location": {"type": "string", "minLength": 1}}}
    for kind, prefix in (("skill", "SK"), ("mission", "MS")):
        out[f"{kind}.schema.json"] = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"{kind}.schema.json",
            "title": f"OpenAMRobot engineering {kind}",
            "$comment": "Written by tools/engineering_registry.py import from SKILLS_AND_MISSIONS.md of the package",
            "type": "object",
            "required": ["id", "kind", "name", "discipline", "index_entry", "body", "references", "registry_status",
                         "enforcement", "source"],
            "additionalProperties": False,
            "properties": {
                "id": {"type": "string", "pattern": f"^{prefix}-[A-Z]{{2,5}}-[0-9]{{2}}$"},
                "kind": {"const": kind},
                "name": {"type": "string", "minLength": 3},
                "discipline": {"type": "string", "pattern": "^[A-Z]{2,5}$"},
                "index_entry": {"type": "string"},
                "body": {"type": "string", "minLength": 20},
                "references": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
                "registry_status": registry_props["registry_status"],
                "enforcement": registry_props["enforcement"],
                "source": source,
            },
        }
    out["area.schema.json"] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "area.schema.json",
        "title": "Area of the existing 18-area standard",
        "$comment": "Written by tools/engineering_registry.py import from existing/existing_maturity_and_missions.yaml",
        "type": "object",
        "required": ["number", "name", "requirements", "registry_status", "enforcement"],
        "properties": {
            "number": {"type": "integer", "minimum": 1},
            "name": {"type": "string", "minLength": 3},
            "requirements": {"type": "array", "items": {"type": "string"}},
            "m3_indicators": {"type": "array", "items": {"type": "string"}},
            "registry_status": registry_props["registry_status"],
            "enforcement": registry_props["enforcement"],
        },
    }
    out[FILE_SCHEMA] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": FILE_SCHEMA,
        "title": "Engineering registry data file",
        "type": "object",
        "required": ["schema_version", "kind", "title", "status", "source", "count", "records"],
        "properties": {
            "schema_version": {"const": SCHEMA_VERSION},
            "kind": {"enum": list(KINDS)},
            "title": {"type": "string", "minLength": 3},
            "status": {"type": "string", "pattern": "^PROPOSED"},
            "source": {"type": "object", "required": ["package", "file", "sha256"],
                       "properties": {"package": {"type": "string"}, "file": {"type": "string"},
                                      "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}}},
            "count": {"type": "integer", "minimum": 0},
            "robot": {"type": "string", "pattern": "^[a-z0-9][a-z0-9_.-]*$"},
            "variants": {"type": "array", "items": {"type": "string", "pattern": "^[a-z0-9_]+$"}, "minItems": 1},
            "records": {"type": "array"},
        },
        "allOf": [{"if": {"properties": {"kind": {"const": "profile"}}},
                   "then": {"required": ["robot", "variants"]}}],
    }
    return out


HEADING_RX = re.compile(r"^#### ((?:SK|MS)-([A-Z]{2,5})-[0-9]{2}) (.+?)\s*$")


def parse_skills(path, redactor, package_name, digest):
    """Skills and missions from SKILLS_AND_MISSIONS.md: index table rows plus one section each."""
    lines = path.read_text(encoding="utf-8").splitlines()
    index = {}
    for line in lines:
        m = re.match(r"^\| ((?:SK|MS)-[A-Z]{2,5}-[0-9]{2}) \| (.*?) \| ([A-Z]{2,5}) \| (.*?) \|\s*$", line)
        if m and m.group(1) not in index:
            index[m.group(1)] = (m.group(2), m.group(3), m.group(4))
    records, i = [], 0
    while i < len(lines):
        m = HEADING_RX.match(lines[i])
        if not m:
            i += 1
            continue
        start, j = i, i + 1
        while j < len(lines) and not re.match(r"^#{1,4} ", lines[j]) and lines[j].strip() != "---":
            j += 1
        body = "\n".join(lines[start + 1:j]).strip("\n")
        sid, discipline, name = m.group(1), m.group(2), m.group(3)
        kind = "skill" if sid.startswith("SK-") else "mission"
        body = redactor.text(body)
        refs = sorted({r for r in ID_RX.findall(body) if r != sid}, key=natural_key)
        records.append({
            "id": sid,
            "kind": kind,
            "name": redactor.text(name),
            "discipline": discipline,
            "index_entry": redactor.text(index.get(sid, ("", "", ""))[2]),
            "body": body,
            "references": refs,
            "registry_status": "PROPOSED",
            "enforcement": "unarmed",
            "source": {"ref": f"{package_name}/SKILLS_AND_MISSIONS.md", "revision": f"sha256 {digest}",
                       "location": f"line {start + 1}"},
        })
        i = j
    return records, index


def natural_key(value):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", value)]


def split_ids(text):
    return [t for t in ID_RX.findall(text or "")]


def build_crosswalk(package, redactor):
    rows = []
    cw = package / "crosswalk"
    with open(cw / "CROSSWALK_EXISTING_IDS.csv", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            relation = r["disposition"].split(";")[0].strip()
            targets = split_ids(r["extended_by"]) or [""]
            note = f"area {r['area']}; enforced now: {r['enforced_now']}; disposition: {r['disposition']}"
            for t in targets:
                rows.append(["existing_id", r["id"], relation, id_kind(t) or "none" if t else "none", t,
                             "crosswalk/CROSSWALK_EXISTING_IDS.csv", r["short_text"], note])
    with open(cw / "CROSSWALK_COMPANION_FILE.csv", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            targets = list(dict.fromkeys(split_ids(r["targets"]))) or [""]
            note = (f"{r['document']} section {r['section']}; verdict: {r['verdict']}; mapped by: {r['mapped_by']}; "
                    f"targets: {r['targets']}; note: {r['note']}")
            for t in targets:
                rows.append(["companion_item", r["ref"], r["disposition"], id_kind(t) or "none" if t else "none", t,
                             "crosswalk/CROSSWALK_COMPANION_FILE.csv", r["text"], note])
    with open(cw / "RETIRED_IDS.csv", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(["retired_id", r["retired_id"], "retired", id_kind(r["surviving_id"]) or "none",
                         r["surviving_id"], "crosswalk/RETIRED_IDS.csv", f"{r['record']} retired on {r['retired_on']}",
                         r["reason"]])
    rows = [[redactor.text(c) for c in row] for row in rows]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CROSSWALK_FIELDS)
    writer.writerows(rows)
    return buf.getvalue(), len(rows)


def data_file(kind, title, package_name, rel, digest, records, **extra):
    doc = {"schema_version": SCHEMA_VERSION, "kind": kind, "title": title, "status": STATUS_TEXT,
           "source": {"package": package_name, "file": rel, "sha256": digest}}
    doc.update(extra)
    doc["count"] = len(records)
    doc["records"] = records
    return dump_yaml(doc)


def run_import(package, out, redaction_file, date, decisions_path, repository=None):
    package = Path(package).resolve()
    name = package.name
    checked, mismatches, unlisted = verify_manifest(package)
    if mismatches:
        raise RuntimeError(f"MANIFEST.sha256 mismatch for {len(mismatches)} file(s): {', '.join(mismatches[:10])}")
    redactor = Redactor(load_private_redactions(redaction_file))
    decision_ids = {e["id"] for e in (load_yaml(decisions_path).get("decisions") or [])} if decisions_path else set()
    files = {}

    def digest(rel):
        return sha256(package / rel)

    # Top-level documents must equal the union of their fragments.
    top_rules = {r["id"]: r for r in load_yaml(package / "ENGINEERING_RULES.yaml")["rules"]}
    top_metrics = {r["id"]: r for r in load_yaml(package / "METRICS_REGISTRY.yaml")["metrics"]}
    top_profile = load_yaml(package / "ROBOT_ENGINEERING_PROFILE.yaml")
    seen_rules, seen_metrics = set(), set()

    rule_sources = [("existing/existing_requirements.yaml", "existing_requirements.yaml",
                     "Existing standard: requirements Q01-1 to Q18-n, imported"),
                    ("existing/existing_checks.yaml", "existing_checks.yaml",
                     "Existing standard: rule-card checks, imported")]
    rule_sources += [(f"rules/{p.name}", p.name.lower(), f"Proposed rules, domain group {p.stem}")
                     for p in sorted((package / "rules").glob("*.yaml"))]
    for rel, target, title in rule_sources:
        recs = load_yaml(package / rel)["rules"]
        for r in recs:
            if top_rules.get(r["id"]) != r:
                raise RuntimeError(f"{rel}: {r['id']} differs from ENGINEERING_RULES.yaml")
            seen_rules.add(r["id"])
        recs = [with_fields(redactor.tree(r), "approval", REGISTRY_FIELDS) for r in recs]
        files[f"rules/{target}"] = data_file("rules", title, name, rel, digest(rel), recs)
    metric_sources = [("existing/existing_indicators.yaml", "existing_indicators.yaml",
                       "Existing standard: indicators K01 to K60, imported")]
    metric_sources += [(f"metrics/{p.name}", p.name.lower(), f"Proposed metrics, domain group {p.stem}")
                       for p in sorted((package / "metrics").glob("*.yaml"))]
    for rel, target, title in metric_sources:
        recs = load_yaml(package / rel)["metrics"]
        for r in recs:
            if top_metrics.get(r["id"]) != r:
                raise RuntimeError(f"{rel}: {r['id']} differs from METRICS_REGISTRY.yaml")
            seen_metrics.add(r["id"])
        recs = [with_fields(redactor.tree(r), "status", REGISTRY_FIELDS) for r in recs]
        files[f"metrics/{target}"] = data_file("metrics", title, name, rel, digest(rel), recs)
    if seen_rules != set(top_rules) or seen_metrics != set(top_metrics):
        raise RuntimeError("fragments do not cover ENGINEERING_RULES.yaml or METRICS_REGISTRY.yaml")

    # Robot profile: robot name and variants are profile data, taken from the package.
    frag = load_yaml(package / "profile" / "GT.yaml")["parameters"]
    if frag != top_profile["parameters"]:
        raise RuntimeError("profile/GT.yaml differs from ROBOT_ENGINEERING_PROFILE.yaml")
    pschema = json.loads((package / "schemas" / "robot_profile_parameter.schema.json").read_text(encoding="utf-8"))
    variants = pschema["properties"]["applicability"]["items"]["enum"]
    refs, prof = Counter(), []
    for r in frag:
        rec, entry = profile_record(redactor.tree(r), decision_ids)
        refs["value_ref" if entry else "kept"] += 1
        prof.append(rec)
    robot = re.sub(r"[^a-z0-9]+", "-", top_profile["meta"]["title"].lower()).strip("-")
    robot = re.sub(r"-robot-engineering-profile$", "", robot)
    files[f"profile/{robot.replace('-', '_')}.yaml"] = data_file(
        "profile", redactor.text(top_profile["meta"]["title"]), name, "profile/GT.yaml", digest("profile/GT.yaml"),
        prof, robot=robot, variants=variants, notes=redactor.tree(top_profile["meta"].get("reading_guide") or []))

    # Existing areas, maturity levels and first missions of the 18-area standard.
    rel = "existing/existing_maturity_and_missions.yaml"
    areas_doc = redactor.tree(load_yaml(package / rel))
    areas = [with_fields(a, "weight", REGISTRY_FIELDS) for a in areas_doc.pop("areas")]
    files["rules/existing_areas.yaml"] = data_file(
        "areas", "Existing standard: 18 areas, maturity levels, cards and first missions, imported", name, rel,
        digest(rel), areas, **{("standard_source" if k == "source" else k): v for k, v in areas_doc.items()})

    skills_md = package / "SKILLS_AND_MISSIONS.md"
    sm, index = parse_skills(skills_md, redactor, name, digest("SKILLS_AND_MISSIONS.md"))
    if {r["id"] for r in sm} != set(index):
        raise RuntimeError("SKILLS_AND_MISSIONS.md: index and sections name different IDs")
    for kind in ("skill", "mission"):
        recs = [r for r in sm if r["kind"] == kind]
        files[f"skills_missions/{kind}s.yaml"] = data_file(
            f"{kind}s", f"Proposed {kind}s", name, "SKILLS_AND_MISSIONS.md", digest("SKILLS_AND_MISSIONS.md"), recs)

    crosswalk, cw_rows = build_crosswalk(package, redactor)
    files[CROSSWALK] = crosswalk
    for sname, schema in patch_schemas(package).items():
        files[f"schemas/{sname}"] = json.dumps(schema, indent=1, ensure_ascii=False) + "\n"

    out = Path(out)
    for rel, text in sorted(files.items()):
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    markers = []
    if decisions_path:
        markers = mark_decision_quotes(out, sorted(r for r in files if r.endswith(".yaml")), decisions_path,
                                       repository)
    files["SOURCE.md"] = source_md(package, name, checked, unlisted, date, redactor.counts, refs, files, cw_rows,
                                   markers)
    (out / "SOURCE.md").write_text(files["SOURCE.md"], encoding="utf-8")
    return files


def source_md(package, name, checked, unlisted, date, redactions, refs, files, cw_rows, markers=()):
    manifest_sha = sha256(package / "MANIFEST.sha256")
    counts = registry_counts_from_texts(files)
    lines = [
        "# Source of the engineering registry",
        "",
        f"Source package: {name} (private; not in any repository).",
        f"MANIFEST.sha256 of the package: sha256 {manifest_sha}.",
        f"Verification: {checked} of {checked} listed files match their sha256; "
        f"{len(unlisted)} file(s) present but not listed.",
        f"Imported on: {date}, by `tools/engineering_registry.py import` (regenerate with the same command and "
        "`--check` to compare byte for byte; the private redaction file is kept with the source package).",
        "",
        "Status: every record is PROPOSED and unarmed (`registry_status: PROPOSED`, `enforcement: unarmed`).",
        "Nothing here is a gate, a schedule, an installed skill or an approved value. decisions.yaml stays the only",
        "register of approved values: a profile parameter that is APPROVED or DECIDED_NOT_SYNCED has `value: null`",
        "and points to its decisions.yaml entry in `value_ref`, or says why in `value_withheld`.",
        "",
        "## Counts",
        "",
        "| Item | Count |",
        "|---|---|",
    ]
    lines += [f"| {k} | {v} |" for k, v in counts.items()]
    lines += [f"| crosswalk rows | {cw_rows} |",
              f"| profile values pointing to decisions.yaml | {refs['value_ref']} |", ""]
    lines += [
        "## Files",
        "",
        "| File | Source file in the package |",
        "|---|---|",
    ]
    for rel, text in sorted(files.items()):
        if rel.endswith(".yaml"):
            src = yaml.safe_load(text)["source"]
            lines.append(f"| {rel} | {src['file']} (sha256 {src['sha256'][:12]}) |")
    lines += [
        f"| {CROSSWALK} | crosswalk/CROSSWALK_EXISTING_IDS.csv, crosswalk/CROSSWALK_COMPANION_FILE.csv, "
        "crosswalk/RETIRED_IDS.csv |",
        "| schemas/*.schema.json | schemas/ of the package, patched (see below); skill, mission, area and file "
        "schemas written by the import |",
        "",
        "## Transformations",
        "",
        "- Records are copied field for field; IDs, classes, thresholds, baselines and NOT_MEASURED states are "
        "unchanged. Two fields are added to every record: `registry_status: PROPOSED` and `enforcement: unarmed`.",
        "- Robot profile: `value` of APPROVED and DECIDED_NOT_SYNCED parameters is replaced by `value_ref` "
        "(decisions.yaml entry) and, where no entry holds the value, `value_withheld`. Conflict evidence is kept.",
        "- Profile `applicability` is checked against the `variants` of the profile file, so the tool holds no "
        "robot constants.",
        "- Skills and missions are parsed from SKILLS_AND_MISSIONS.md: one record per section, with the index "
        "entry and the IDs the section names (`references`).",
        f"- {len(markers)} imported line(s) quote a value that decisions.yaml contradicts (evidence of a dispute, "
        "a superseded issue or a proposal). The text is kept; the line above carries `decision-allow: <ID> "
        "<reason>` for the entry's reviewer: "
        + (", ".join(f"{rel} ({did})" for rel, did in markers) or "none") + ".",
        "",
        "## Removed for publication",
        "",
        "The package was written for a private review. Replaced in every imported string (occurrences):",
        "",
        "| Category | Replaced | Replacement |",
        "|---|---|---|",
    ]
    repl = {"person_name": "role in brackets, for example [founder]", "application_name": "Use_Case_1",
            "local_path": "[private workspace path]", "drive_id": "[ID withheld, private source]",
            "internal_link": "[internal link withheld]", "email": "[contact withheld]",
            "phone": "[contact withheld]", "credential": "[credential withheld]"}
    for cat in sorted(set(repl) | set(redactions)):
        lines.append(f"| {cat} | {redactions.get(cat, 0)} | {repl.get(cat, 'see private file')} |")
    lines += [
        "",
        "Not imported (held in the private package): evidence reports, source ledger, open questions, backlog, "
        "companion and ledger fragments, review report and plan. They carry internal document IDs, a chat channel "
        "ID, account and team names. Price scan of the imported text: 0 amounts.",
        "",
    ]
    return "\n".join(lines)


def registry_counts_from_texts(files):
    recs = {}
    for rel, text in files.items():
        if rel.endswith(".yaml") and rel.split("/")[0] in SUBDIRS:
            doc = yaml.safe_load(text)
            recs.setdefault(doc["kind"], []).extend(doc["records"])
    return summarize(recs)


def summarize(recs):
    c = OrderedDict()
    rules = recs.get("rules", [])
    c["existing requirements (Qaa-n)"] = sum(1 for r in rules if r["record_type"] == "imported" and r["id"].startswith("Q"))
    c["existing rule-card checks"] = sum(1 for r in rules if r["record_type"] == "imported" and not r["id"].startswith("Q"))
    c["proposed rules"] = sum(1 for r in rules if r["record_type"] == "proposed")
    for cls in ("hard_gate", "warning", "baseline_only", "research_target"):
        c[f"proposed rules, class {cls} (unarmed)"] = sum(
            1 for r in rules if r["record_type"] == "proposed" and r["class"] == cls)
    metrics = recs.get("metrics", [])
    c["existing indicators (K01 to K60)"] = sum(1 for m in metrics if m["record_type"] == "imported")
    c["proposed metrics"] = sum(1 for m in metrics if m["record_type"] == "proposed")
    c["proposed metrics with a review baseline"] = sum(
        1 for m in metrics if m["record_type"] == "proposed" and (m.get("baseline") or {}).get("state") == "MEASURED")
    c["proposed metrics NOT_MEASURED"] = sum(
        1 for m in metrics if m["record_type"] == "proposed" and (m.get("baseline") or {}).get("state") == "NOT_MEASURED")
    prof = recs.get("profile", [])
    c["profile parameters"] = len(prof)
    for st in ("APPROVED", "DECIDED_NOT_SYNCED", "DISPUTED", "PROPOSED", "UNVERIFIED"):
        c[f"profile parameters, {st}"] = sum(1 for p in prof if p.get("approval_status") == st)
    c["profile parameters quarantined"] = sum(1 for p in prof if p.get("quarantined"))
    c["skills"] = len(recs.get("skills", []))
    c["missions"] = len(recs.get("missions", []))
    c["existing areas"] = len(recs.get("areas", []))
    c["records armed"] = sum(1 for v in recs.values() for r in v if r.get("enforcement") != "unarmed")
    return c


# ---------------------------------------------------------------- validate


def load_registry(directory):
    """Return (files, errors): files maps a relative path to its parsed document."""
    directory = Path(directory)
    files, errors = {}, []
    for sub in SUBDIRS:
        for path in sorted((directory / sub).glob("*.yaml")):
            rel = path.relative_to(directory).as_posix()
            try:
                files[rel] = load_yaml(path)
            except yaml.YAMLError as exc:
                errors.append(f"{rel}: YAML error: {exc}")
    return files, errors


def load_crosswalk(directory):
    path = Path(directory) / CROSSWALK
    if not path.is_file():
        return None
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def decision_ids_from(path):
    if not path or not Path(path).is_file():
        return None
    return {e["id"] for e in (load_yaml(path).get("decisions") or [])}


def public_scan(directory, deny):
    import check_public_extract as pe

    findings = []
    local = re.compile(r"(?<![\w.])/home/[^\s'\"`,;)\]]+")
    for path in sorted(Path(directory).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(directory).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for rule, rx in list(pe.RULES.items()) + [("local-path", local)]:
                for m in rx.finditer(line):
                    findings.append(f"{rel}:{number}: public hygiene {rule}: {m.group(0)[:60]}")
            for rx in deny:
                if rx.search(line):
                    findings.append(f"{rel}:{number}: deny-list term (pattern {rx.pattern})")
    return findings


def validate(directory, decisions=None, deny=()):
    """Return (errors, counts) for a registry directory."""
    from jsonschema import Draft202012Validator

    directory = Path(directory)
    errors = []
    schemas = {}
    for name in set(ITEM_SCHEMA.values()) | {FILE_SCHEMA}:
        path = directory / "schemas" / name
        if not path.is_file():
            errors.append(f"schemas/{name}: missing")
            continue
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        schemas[name] = Draft202012Validator(schema)
    if errors:
        return errors, OrderedDict()
    files, load_errors = load_registry(directory)
    errors += load_errors
    if not files:
        errors.append("no registry data files found")
    records = {}  # kind -> list of (rel, record)
    robots = {}
    for rel, doc in files.items():
        for e in schemas[FILE_SCHEMA].iter_errors(doc):
            errors.append(f"{rel}: file header: {e.message}")
        if not isinstance(doc, dict) or doc.get("kind") not in KINDS or not isinstance(doc.get("records"), list):
            continue
        kind = doc["kind"]
        if doc.get("count") != len(doc["records"]):
            errors.append(f"{rel}: count {doc.get('count')} but {len(doc['records'])} records")
        if kind == "profile":
            robot = doc.get("robot")
            if robot in robots:
                errors.append(f"{rel}: robot {robot!r} also profiled in {robots[robot]}")
            robots[robot] = rel
        validator = schemas[ITEM_SCHEMA[kind]]
        for rec in doc["records"]:
            rid = rec.get("id", rec.get("number")) if isinstance(rec, dict) else None
            for e in validator.iter_errors(rec):
                where = "/".join(str(p) for p in e.absolute_path)
                errors.append(f"{rel}: {rid}: schema: {where + ': ' if where else ''}{e.message[:200]}")
            if not isinstance(rec, dict):
                continue
            records.setdefault(kind, []).append((rel, rec))
            if rec.get("enforcement") != "unarmed":
                errors.append(f"{rel}: {rid}: ARMED: enforcement is {rec.get('enforcement')!r}; the registry is "
                              "data only and no record may be armed")
            if rec.get("registry_status") != "PROPOSED":
                errors.append(f"{rel}: {rid}: registry_status is {rec.get('registry_status')!r}, not PROPOSED")
            if kind == "rules" and (rec.get("approval") or {}).get("status") != "PROPOSED":
                errors.append(f"{rel}: {rid}: approval status is not PROPOSED")
            if kind == "profile":
                for v in rec.get("applicability") or []:
                    if v not in (doc.get("variants") or []):
                        errors.append(f"{rel}: {rid}: applicability {v!r} is not a variant of robot {doc.get('robot')!r}")

    # Unique IDs: one namespace for rules, metrics, skills and missions; profile IDs per robot.
    owners = {}
    for kind in ("rules", "metrics", "skills", "missions"):
        for rel, rec in records.get(kind, []):
            rid = rec.get("id")
            if rid in owners:
                errors.append(f"{rel}: duplicate ID {rid} (also in {owners[rid]})")
            owners.setdefault(rid, rel)
    profile_ids = {}
    for rel, rec in records.get("profile", []):
        key = (rel, rec.get("id"))
        if key in profile_ids:
            errors.append(f"{rel}: duplicate ID {rec.get('id')}")
        profile_ids[key] = rel
        if rec.get("id") in owners:
            errors.append(f"{rel}: profile ID {rec.get('id')} collides with {owners[rec.get('id')]}")
    known = set(owners) | {rid for _, rid in profile_ids}

    crosswalk = load_crosswalk(directory)
    retired = {}
    if crosswalk is None:
        errors.append(f"{CROSSWALK}: missing")
        crosswalk = []
    else:
        if crosswalk and list(crosswalk[0].keys()) != CROSSWALK_FIELDS:
            errors.append(f"{CROSSWALK}: header must be {','.join(CROSSWALK_FIELDS)}")
        retired = {r["source_id"]: r["target_id"] for r in crosswalk if r.get("source_kind") == "retired_id"}
        for rid in sorted(set(retired) & known):
            errors.append(f"{CROSSWALK}: retired ID {rid} is reused by a record")

    def resolve(ref, where):
        kind = id_kind(ref)
        if kind in REGISTRY_KINDS and ref not in known:
            if ref in retired and retired[ref] in known:
                return
            errors.append(f"{where}: reference {ref} does not resolve to a registry record")

    for rel, rec in records.get("rules", []):
        cw = rec.get("crosswalk") or {}
        for ref in cw.get("existing_ids") or []:
            resolve(ref, f"{rel}: {rec['id']}: crosswalk.existing_ids")
        metric = (rec.get("measurement") or {}).get("metric")
        if metric:
            resolve(metric, f"{rel}: {rec['id']}: measurement.metric")
    for rel, rec in records.get("metrics", []):
        for ref in rec.get("linked_rules") or []:
            resolve(ref, f"{rel}: {rec['id']}: linked_rules")
    for kind in ("skills", "missions"):
        for rel, rec in records.get(kind, []):
            for ref in rec.get("references") or []:
                resolve(ref, f"{rel}: {rec['id']}: references")
    for rel, rec in records.get("areas", []):
        for ref in (rec.get("requirements") or []) + (rec.get("m3_indicators") or []):
            resolve(ref, f"{rel}: area {rec.get('number')}")
    for n, row in enumerate(crosswalk, 2):
        for col in ("source_id", "target_id"):
            ref = row.get(col) or ""
            kind_col = "target_kind" if col == "target_id" else None
            if kind_col and ref and row.get(kind_col) != id_kind(ref):
                errors.append(f"{CROSSWALK}:{n}: target_kind {row.get(kind_col)!r} does not match {ref}")
            if row.get("source_kind") == "retired_id" and col == "source_id":
                continue
            if ref:
                resolve(ref, f"{CROSSWALK}:{n}: {col}")

    ids = decision_ids_from(decisions)
    for rel, rec in records.get("profile", []):
        ref = rec.get("value_ref")
        if ref:
            entry = ref.split("#", 1)[1]
            if ids is None:
                errors.append(f"{rel}: {rec['id']}: value_ref {ref} cannot be checked: decisions register not found")
            elif entry not in ids:
                errors.append(f"{rel}: {rec['id']}: value_ref {ref} is not an entry of decisions.yaml")

    errors += public_scan(directory, deny)
    counts = summarize({k: [r for _, r in v] for k, v in records.items()})
    counts["robot profiles"] = len(robots)
    counts["crosswalk rows"] = len(crosswalk)
    counts["companion items in the crosswalk"] = len({r["source_id"] for r in crosswalk
                                                      if r.get("source_kind") == "companion_item"})
    counts["existing IDs in the crosswalk"] = len({r["source_id"] for r in crosswalk
                                                   if r.get("source_kind") == "existing_id"})
    counts["retired IDs"] = len(retired)
    return errors, counts


def counts_only(directory):
    files, errors = load_registry(directory)
    recs = {}
    for doc in files.values():
        if isinstance(doc, dict) and doc.get("kind") in KINDS:
            recs.setdefault(doc["kind"], []).extend(doc.get("records") or [])
    counts = summarize(recs)
    counts["robot profiles"] = sum(1 for d in files.values() if isinstance(d, dict) and d.get("kind") == "profile")
    crosswalk = load_crosswalk(directory) or []
    counts["crosswalk rows"] = len(crosswalk)
    return errors, counts


# ---------------------------------------------------------------- CLI


def print_counts(counts):
    for k, v in counts.items():
        print(f"  {k}: {v}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)
    pi = sub.add_parser("import", help="import a review package into a registry directory")
    pi.add_argument("package", type=Path)
    pi.add_argument("out", type=Path)
    pi.add_argument("--redactions", type=Path, required=True, help="private YAML with replace rules")
    pi.add_argument("--date", required=True, help="import date written to SOURCE.md (YYYY-MM-DD)")
    pi.add_argument("--decisions", type=Path, default=ROOT / "decisions.yaml")
    pi.add_argument("--repository", default=".github",
                    help="repository whose decisions.yaml scope marks quoted values (default .github)")
    pi.add_argument("--check", action="store_true", help="regenerate and compare with OUT; write nothing")
    pv = sub.add_parser("validate", help="validate a registry directory")
    pv.add_argument("directory", type=Path)
    pv.add_argument("--decisions", type=Path, default=ROOT / "decisions.yaml")
    pv.add_argument("--deny-list", type=Path, help="YAML with a deny list of patterns (private terms)")
    pv.add_argument("--json", type=Path)
    pc = sub.add_parser("counts", help="print record counts")
    pc.add_argument("directory", type=Path)
    pc.add_argument("--json", type=Path)
    a = p.parse_args(argv)

    if a.command == "import":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
            print("--date must be YYYY-MM-DD", file=sys.stderr)
            return 2
        target = Path(tempfile.mkdtemp()) if a.check else a.out
        try:
            run_import(a.package, target, a.redactions, a.date, a.decisions, a.repository)
        except (OSError, RuntimeError, ValueError, KeyError, yaml.YAMLError) as exc:
            print(f"IMPORT FAILED: {exc}", file=sys.stderr)
            return 2
        if a.check:
            try:
                diff = [str(p.relative_to(target)) for p in sorted(target.rglob("*")) if p.is_file()
                        and (not (a.out / p.relative_to(target)).is_file()
                             or (a.out / p.relative_to(target)).read_bytes() != p.read_bytes())]
            finally:
                shutil.rmtree(target, ignore_errors=True)
            for d in diff:
                print(f"DIFFERS: {d}")
            print(f"import --check: {len(diff)} file(s) differ")
            return 1 if diff else 0
        errors, counts = validate(a.out, a.decisions)
        print(f"imported into {a.out}")
        print_counts(counts)
        for e in errors:
            print(f"ERROR {e}")
        return 1 if errors else 0

    if a.command == "validate":
        if not a.directory.is_dir():
            print(f"not a directory: {a.directory}", file=sys.stderr)
            return 2
        try:
            deny = load_deny_list(a.deny_list)
        except (OSError, yaml.YAMLError, re.error) as exc:
            print(f"deny list: {exc}", file=sys.stderr)
            return 2
        errors, counts = validate(a.directory, a.decisions, deny)
        for e in errors:
            print(f"ERROR {e}")
        print("counts:")
        print_counts(counts)
        if a.json:
            a.json.write_text(json.dumps({"errors": errors, "counts": counts}, indent=2), encoding="utf-8")
        print(f"result: {'FAIL' if errors else 'PASS'}, {len(errors)} error(s)")
        return 1 if errors else 0

    errors, counts = counts_only(a.directory)
    for e in errors:
        print(f"ERROR {e}")
    print_counts(counts)
    if a.json:
        a.json.write_text(json.dumps(counts, indent=2), encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
