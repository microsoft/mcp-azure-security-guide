"""Load docs/data/*.yml, validate each file against its JSON Schema, and check every cross-reference.

All problems are collected and raised together as one GuideError. Each message names the file, the entry
id, and the bad value, for example "risks.yml: risk MCP03: services: no service 'apim2' in azure_services.yml".
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from pymdownx.slugs import slugify

from guide_lib import GuideError

FILES = ("risks", "azure_services", "frameworks", "incidents", "sherpa", "journey")
OPTIONAL_FILES = ("moved_anchors",)
PAGE_SCHEMA = "page.schema.json"
# Must match the pymdownx.tabbed slugify setting in mkdocs.yml, which makes each Start here tab id from its label.
slug = slugify(case="lower")
NOT_ON_RISK_PAGES = ("summary", "icon", "journey", "hero")

Entry = dict[str, Any]
Exists = Callable[[str], bool]


class _Loader(yaml.SafeLoader):
    """Safe YAML that keeps dates as ISO strings, so the data stays JSON-shaped for schemas and templates."""


_Loader.yaml_implicit_resolvers = {
    first: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


@dataclass(frozen=True)
class Guide:
    """The validated data files, indexed by id. Every index keeps data-file order."""

    files: dict[str, Any]
    risks: dict[str, Entry]
    coverage: dict[str, Entry]
    statuses: dict[str, Entry]
    services: dict[str, Entry]
    capabilities: dict[str, Entry]
    frameworks: dict[str, Entry]
    framework_items: dict[str, dict[str, Entry]]
    incidents: dict[str, Entry]
    camps: dict[str, Entry]
    adoption: dict[str, Entry]
    reader_paths: dict[str, Entry]
    moved_anchors: dict[str, str]

    def camps_for(self, risk_id: str) -> list[tuple[Entry, bool]]:
        """(camp, has a lab step) for every sherpa.yml camp that covers the risk, in sherpa.yml order."""
        return [
            (camp, cover["lab"]) for camp in self.camps.values() for cover in camp["covers"] if cover["risk"] == risk_id
        ]


def read_yaml(path: Path) -> Any:
    try:
        return yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)
    except yaml.YAMLError as error:
        raise GuideError(f"{path.name}: invalid YAML: {error}") from None


def load_guide(data_dir: Path, schema_dir: Path, *, page_exists: Exists, icon_exists: Exists) -> Guide:
    """Every data file, validated. page_exists takes a docs-relative path; icon_exists takes an icon name."""
    files: dict[str, Any] = {name: {} for name in OPTIONAL_FILES}
    errors: list[str] = []
    for name in FILES + OPTIONAL_FILES:
        path = data_dir / f"{name}.yml"
        if not path.is_file():
            if name in FILES:
                errors.append(f"{path.name}: not found in {data_dir}")
            continue
        try:
            files[name] = read_yaml(path)
        except GuideError as error:
            errors.append(str(error))
            continue
        if files[name] is None and name in OPTIONAL_FILES:
            files[name] = {}
        errors += schema_errors(files[name], schema_dir / f"{name}.schema.json", path.name)
    if errors:
        raise GuideError(_report(errors))

    guide = _index(files, errors)
    errors += _reference_errors(guide, page_exists, icon_exists)
    if errors:
        raise GuideError(_report(errors))
    return guide


def schema_errors(instance: Any, schema: Path, source: str) -> list[str]:
    """One "source: location: message" line per schema violation, or an empty list."""
    validator = Draft202012Validator(
        json.loads(schema.read_text(encoding="utf-8")), format_checker=Draft202012Validator.FORMAT_CHECKER
    )
    found = sorted(validator.iter_errors(instance), key=lambda error: [str(part) for part in error.absolute_path])
    return [f"{source}: {_location(instance, error.absolute_path)}: {error.message}" for error in found]


def front_matter_errors(
    meta: Mapping[str, Any], src_uri: str, guide: Guide, schema_dir: Path, *, page_exists: Exists, icon_exists: Exists
) -> list[str]:
    """Problems in one page's front matter: the page schema first, then its references into the data."""
    where = f"{src_uri}: front matter"
    errors = schema_errors(dict(meta), schema_dir / PAGE_SCHEMA, where)
    if errors:
        return errors
    if "risk" in meta:
        errors += [
            f"{where}: {key}: not allowed on a risk page; risks.yml holds the summary and icon"
            for key in NOT_ON_RISK_PAGES
            if key in meta
        ]
        risk = guide.risks.get(meta["risk"])
        if risk is None:
            errors.append(f"{where}: risk: no risk {meta['risk']!r} in risks.yml")
        elif risk["page"] != src_uri:
            errors.append(f"{where}: risk: risks.yml gives {meta['risk']} the page {risk['page']}, not this page")
    if "journey" in meta and meta["journey"] not in guide.adoption:
        errors.append(f"{where}: journey: no adoption step {meta['journey']!r} in journey.yml")
    if "icon" in meta and not icon_exists(meta["icon"]):
        errors.append(f"{where}: icon: no Material Design icon named {meta['icon']!r}")
    for key, action in meta.get("hero", {}).items():
        if isinstance(action, dict) and not page_exists(action["page"]):
            errors.append(f"{where}: hero.{key}.page: {action['page']!r} does not exist")
    return errors


def _location(instance: Any, path: Iterable[Any]) -> str:
    """A path such as risks[MCP03].coverage that names list entries by their id where they have one."""
    text, node = "", instance
    for key in path:
        node = node[key]
        if isinstance(key, int):
            label = node.get("id") if isinstance(node, dict) and isinstance(node.get("id"), str) else key
            text += f"[{label}]"
        else:
            text += f".{key}" if text else str(key)
    return text or "top level"


def _report(errors: list[str]) -> str:
    return f"{len(errors)} problem(s) in the guide data:\n" + "\n".join(f"  {error}" for error in errors)


def _by_id(entries: Iterable[Entry], where: str, errors: list[str]) -> dict[str, Entry]:
    index: dict[str, Entry] = {}
    for entry in entries:
        if entry["id"] in index:
            errors.append(f"{where}: duplicate id {entry['id']!r}")
        index[entry["id"]] = entry
    return index


def _index(files: dict[str, Any], errors: list[str]) -> Guide:
    services = files["azure_services"]
    frameworks = _by_id(files["frameworks"]["frameworks"], "frameworks.yml: frameworks", errors)
    return Guide(
        files=files,
        risks=_by_id(files["risks"]["risks"], "risks.yml: risks", errors),
        coverage=_by_id(files["risks"]["coverage_levels"], "risks.yml: coverage_levels", errors),
        statuses=_by_id(services["statuses"], "azure_services.yml: statuses", errors),
        services=_by_id(services["services"], "azure_services.yml: services", errors),
        capabilities=_by_id(services["capabilities"], "azure_services.yml: capabilities", errors),
        frameworks=frameworks,
        framework_items={
            framework_id: _by_id(framework["items"], f"frameworks.yml: framework {framework_id}: items", errors)
            for framework_id, framework in frameworks.items()
        },
        incidents=_by_id(files["incidents"]["incidents"], "incidents.yml: incidents", errors),
        camps=_by_id(files["sherpa"]["camps"], "sherpa.yml: camps", errors),
        adoption=_by_id(files["journey"]["adoption"], "journey.yml: adoption", errors),
        reader_paths=_by_id(files["journey"]["reader_paths"], "journey.yml: reader_paths", errors),
        moved_anchors=files["moved_anchors"],
    )


def _reference_errors(guide: Guide, page_exists: Exists, icon_exists: Exists) -> list[str]:
    errors: list[str] = []

    def unknown(where: str, ids: Iterable[str], known: Mapping[str, Any], what: str, source: str) -> None:
        errors.extend(f"{where}: no {what} {item!r} in {source}" for item in ids if item not in known)

    def page(where: str, path: str) -> None:
        if not page_exists(path):
            errors.append(f"{where}: {path!r} does not exist under docs/")

    edition = guide.files["risks"]["edition"]
    for risk in guide.risks.values():
        where = f"risks.yml: risk {risk['id']}"
        if risk["owasp_id"] != f"{risk['id']}:{edition}":
            errors.append(f"{where}: owasp_id: {risk['owasp_id']!r} does not match id {risk['id']} and edition {edition}")
        unknown(f"{where}: coverage", [risk["coverage"]], guide.coverage, "coverage level", "coverage_levels")
        unknown(f"{where}: services", risk["services"], guide.services, "service", "azure_services.yml")
        unknown(f"{where}: related", risk["related"], guide.risks, "risk", "risks.yml")
        if risk["id"] in risk["related"]:
            errors.append(f"{where}: related: lists itself")
        unknown(f"{where}: incidents", risk["incidents"], guide.incidents, "incident", "incidents.yml")
        for incident_id in risk["incidents"]:
            if incident_id in guide.incidents and risk["id"] not in guide.incidents[incident_id]["risks"]:
                errors.append(f"{where}: incidents: {incident_id!r} does not list {risk['id']} in its risks")
        unknown(f"{where}: crosswalk", risk["crosswalk"], guide.frameworks, "framework", "frameworks.yml")
        for framework_id in guide.frameworks.keys() - risk["crosswalk"].keys():
            errors.append(f"{where}: crosswalk: no entry for framework {framework_id!r}; use primary: [] for no match")
        for framework_id, mapping in risk["crosswalk"].items():
            items = guide.framework_items.get(framework_id, {})
            for key in ("primary", "secondary"):
                unknown(f"{where}: crosswalk.{framework_id}.{key}", mapping.get(key, []), items, "item", framework_id)
        page(f"{where}: page", risk["page"])
        if not icon_exists(risk["icon"]):
            errors.append(f"{where}: icon: no Material Design icon named {risk['icon']!r}")

    for capability in guide.capabilities.values():
        where = f"azure_services.yml: capability {capability['id']}"
        unknown(f"{where}: service", [capability["service"]], guide.services, "service", "services")
        unknown(f"{where}: status", [capability["status"]], guide.statuses, "status", "statuses")

    for incident in guide.incidents.values():
        where = f"incidents.yml: incident {incident['id']}"
        unknown(f"{where}: risks", incident["risks"], guide.risks, "risk", "risks.yml")
        unknown(f"{where}: controls", incident.get("controls", []), guide.capabilities, "capability", "azure_services.yml")

    for camp in guide.camps.values():
        where = f"sherpa.yml: camp {camp['id']}"
        covered = [cover["risk"] for cover in camp["covers"]]
        unknown(f"{where}: covers", covered, guide.risks, "risk", "risks.yml")
        errors.extend(f"{where}: covers: {risk} appears twice" for risk in sorted(set(covered)) if covered.count(risk) > 1)

    for step in guide.adoption.values():
        page(f"journey.yml: adoption step {step['id']}: page", step["page"])
    for path in guide.reader_paths.values():
        where = f"journey.yml: reader path {path['id']}"
        if path["id"] != slug(path["label"], "-"):
            errors.append(
                f"{where}: id must be {slug(path['label'], '-')!r}, the slug of its label {path['label']!r}, "
                "because the Start here tab takes its id from the label"
            )
        for step in path["steps"]:
            page(f"{where}: steps", step)
        page(f"{where}: end.page", path["end"]["page"])
        if "icon" in path and not icon_exists(path["icon"]):
            errors.append(f"{where}: icon: no Material Design icon named {path['icon']!r}")

    for old, new in guide.moved_anchors.items():
        page(f"moved_anchors.yml: {old}: from", old.partition("#")[0])
        page(f"moved_anchors.yml: {old}: to", new.partition("#")[0])
    return errors
