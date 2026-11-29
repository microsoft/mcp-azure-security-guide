from __future__ import annotations

import json
import posixpath
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from markupsafe import Markup, escape

from guide_lib import GuideError
from guide_lib.context import Context
from guide_lib.data import Entry, slug

DIAGRAMS = "diagrams"
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
BANNER_KINDS_BY_FOLDER = {"adoption": "adoption", "start": "start", "reference": "reference"}


def _get(index: Mapping[str, Entry], key: str, what: str, source: str) -> Entry:
    if key not in index:
        raise GuideError(f"no {what} {key!r} in {source}")
    return index[key]


def _page_risk(ctx: Context, marker: str) -> Entry:
    if "risk" not in ctx.page.meta:
        raise GuideError(f"<!-- guide:{marker} --> belongs on a risk page; add risk: to the front matter")
    return ctx.guide.risks[ctx.page.meta["risk"]]


def service_chip(ctx: Context, service_id: str) -> dict[str, Any]:
    service = _get(ctx.guide.services, service_id, "service", "azure_services.yml")
    return {"kind": "service", "href": service["url"], "id": None, "label": service["short"]}


def risk_chip(ctx: Context, risk_id: str, linked: bool = True) -> dict[str, Any]:
    risk = _get(ctx.guide.risks, risk_id, "risk", "risks.yml")
    href = ctx.page.link(risk["page"]) if linked else None
    return {"kind": "risk", "href": href, "id": risk["id"], "label": risk["title"]}


def camp_chip(camp: Entry) -> dict[str, Any]:
    return {"kind": "camp", "href": camp["url"], "id": None, "label": camp["title"]}


def hover_card_id(ctx: Context) -> str:
    return f"hovercard-{next(ctx.page.counter)}"


def status_badge(ctx: Context, capability: Entry, *, with_note: bool = True) -> dict[str, Any]:
    """A status badge whose hover card holds the day the status was checked, its source, and the capability's note.
    The service catalog prints each note beside its badge, so its cards leave the note out."""
    label = ctx.guide.statuses[capability["status"]]["label"]
    card = {
        "id": hover_card_id(ctx),
        "checked": capability["checked"],
        "source": capability["source"],
        "note": capability.get("note") if with_note else None,
    }
    return {"kind": capability["status"], "label": label, "card": card, "id": None}


def coverage_badge(ctx: Context, risk: Entry, element_id: str | None = None) -> dict[str, Any]:
    label = ctx.guide.coverage[risk["coverage"]]["label"]
    return {"kind": risk["coverage"], "label": label, "card": None, "id": element_id}


def capability(ctx: Context, capability_id: str, *, with_note: bool = True) -> dict[str, Any]:
    entry = _get(ctx.guide.capabilities, capability_id, "capability", "azure_services.yml")
    return {
        "service": service_chip(ctx, entry["service"]),
        "name": entry["name"],
        "source": entry["source"],
        "badge": status_badge(ctx, entry, with_note=with_note),
        "note": entry.get("note"),
    }


def edition(framework_id: str) -> str:
    return framework_id[-4:]


def framework_item(ctx: Context, framework_id: str, item_id: str) -> dict[str, Any]:
    item = ctx.guide.framework_items[framework_id][item_id]
    return {"label": f"{item_id}:{edition(framework_id)}", "name": item["name"], "url": item["url"]}


def primary_items(ctx: Context, risk: Entry) -> list[dict[str, Any]]:
    return [
        framework_item(ctx, framework_id, item_id)
        for framework_id in ctx.guide.frameworks
        for item_id in risk["crosswalk"][framework_id]["primary"]
    ]


def cap_token(ctx: Context, capability_id: str) -> str:
    return ctx.render("cap.html", cap=capability(ctx, capability_id))


def capnote_token(ctx: Context, capability_id: str) -> str:
    entry = _get(ctx.guide.capabilities, capability_id, "capability", "azure_services.yml")
    if "note" not in entry:
        raise GuideError(f"capability {capability_id!r} has no note in azure_services.yml")
    return str(escape(entry["note"]))


def status_token(ctx: Context, capability_id: str) -> str:
    entry = _get(ctx.guide.capabilities, capability_id, "capability", "azure_services.yml")
    return ctx.render("badge.html", badge=status_badge(ctx, entry))


def svc_token(ctx: Context, service_id: str) -> str:
    return ctx.render("ref.html", ref=service_chip(ctx, service_id))


def risk_token(ctx: Context, risk_id: str) -> str:
    return ctx.render("ref.html", ref=risk_chip(ctx, risk_id))


TOKENS: dict[str, Callable[[Context, str], str]] = {
    "cap": cap_token,
    "capnote": capnote_token,
    "status": status_token,
    "svc": svc_token,
    "risk": risk_token,
}


@dataclass(frozen=True)
class RiskCard:
    """A home page risk card: the risk's icon, its title linked to its page, its summary, and its id and coverage."""

    id: str
    title: str
    href: str
    coverage: str
    coverage_label: str
    summary: str
    icon: str


@dataclass(frozen=True)
class PathCard:
    """A home page reader path card: the path's icon, its role linked to the path's tab, and the role's question."""

    icon: str | None
    label: str
    question: str
    href: str


def risk_grid(ctx: Context, _: str | None) -> str:
    cards = [
        RiskCard(
            id=risk["id"],
            title=risk["title"],
            href=ctx.page.link(risk["page"]),
            coverage=risk["coverage"],
            coverage_label=ctx.guide.coverage[risk["coverage"]]["label"],
            summary=risk["summary"],
            icon=risk["icon"],
        )
        for risk in ctx.guide.risks.values()
    ]
    return ctx.render("risk-grid.html", cards=cards)


def risk_matrix(ctx: Context, _: str | None) -> str:
    rows = [
        {
            "risk": risk_chip(ctx, risk["id"]),
            "badge": coverage_badge(ctx, risk),
            "services": [service_chip(ctx, service_id) for service_id in risk["services"]],
            "crosswalk": primary_items(ctx, risk),
            "camps": [{"chip": camp_chip(camp), "lab": lab} for camp, lab in ctx.guide.camps_for(risk["id"])],
        }
        for risk in ctx.guide.risks.values()
    ]
    return ctx.render("risk-matrix.html", rows=rows)


def coverage_legend(ctx: Context, _: str | None) -> str:
    levels = [
        {"badge": {"kind": level["id"], "label": level["label"], "card": None, "id": None}, "definition": level["definition"]}
        for level in ctx.guide.coverage.values()
    ]
    return ctx.render("coverage-legend.html", levels=levels)


def service_catalog(ctx: Context, _: str | None) -> str:
    covered: dict[str, set[str]] = {service_id: set() for service_id in ctx.guide.services}
    for risk in ctx.guide.risks.values():
        for service_id in risk["services"]:
            covered[service_id].add(risk["page"])
    for path, info in ctx.site.pages.items():
        if path not in ctx.site.nav or "service-catalog" in info.markers:
            continue
        for kind, ident in info.tokens:
            if kind == "svc" and ident in covered:
                covered[ident].add(path)
            elif kind in ("cap", "status", "capnote") and ident in ctx.guide.capabilities:
                covered[ctx.guide.capabilities[ident]["service"]].add(path)
    risk_of_page = {risk["page"]: risk["id"] for risk in ctx.guide.risks.values()}
    groups: dict[str, list[dict[str, Any]]] = {}
    for service in ctx.guide.services.values():
        pages = covered[service["id"]]
        view = {
            "id": service["id"],
            "name": service["name"],
            "url": service["url"],
            "aliases": service.get("aliases", []),
            "risks": [risk_chip(ctx, risk_id) for risk_id in sorted(risk_of_page[page] for page in pages if page in risk_of_page)],
            "pages": sorted(
                ({"href": ctx.page.link(page), "title": ctx.site.title(page)} for page in pages if page not in risk_of_page),
                key=lambda page: page["title"],
            ),
            "capabilities": [
                capability(ctx, entry["id"], with_note=False)
                for entry in ctx.guide.capabilities.values()
                if entry["service"] == service["id"]
            ],
        }
        groups.setdefault(service["category"], []).append(view)
    return ctx.render("service-catalog.md", groups=[{"category": key, "services": rows} for key, rows in groups.items()])


def crosswalk(ctx: Context, _: str | None) -> str:
    rows = [
        {
            "risk": risk_chip(ctx, risk["id"]),
            "cells": [
                {
                    "primary": [framework_item(ctx, framework_id, item) for item in mapping["primary"]],
                    "secondary": [framework_item(ctx, framework_id, item) for item in mapping.get("secondary", [])],
                }
                for framework_id, mapping in ((key, risk["crosswalk"][key]) for key in ctx.guide.frameworks)
            ],
            "rationale": risk["crosswalk_rationale"],
        }
        for risk in ctx.guide.risks.values()
    ]
    return ctx.render("crosswalk.html", frameworks=list(ctx.guide.frameworks.values()), rows=rows)


def incidents(ctx: Context, _: str | None) -> str:
    cards = [
        {
            "id": incident["id"],
            "kind": incident["kind"],
            "evidence": incident["evidence"],
            "title": incident["title"],
            "date": incident["date"],
            "summary": incident["summary"],
            "risks": [risk_chip(ctx, risk_id) for risk_id in incident["risks"]],
            "controls": [capability(ctx, cap_id) for cap_id in incident.get("controls", [])],
            "sources": incident["sources"],
        }
        for incident in ctx.guide.incidents.values()
    ]
    return ctx.render("incidents.md", incidents=cards)


def camp_map(ctx: Context, _: str | None) -> str:
    rows = [
        {
            "camp": camp_chip(camp),
            "labs": [risk_chip(ctx, cover["risk"]) for cover in camp["covers"] if cover["lab"]],
            "mentions": [risk_chip(ctx, cover["risk"]) for cover in camp["covers"] if not cover["lab"]],
        }
        for camp in ctx.guide.camps.values()
    ]
    return ctx.render("camp-map.html", rows=rows, protocol_note=ctx.guide.files["sherpa"].get("protocol_note"))


def journey(ctx: Context, _: str | None) -> str:
    ids = list(ctx.guide.adoption)
    current = ids.index(ctx.page.meta["journey"]) if "journey" in ctx.page.meta else None
    steps = [
        {
            "label": step["label"],
            "href": ctx.page.link(step["page"]),
            "state": None if current is None else "current" if index == current else "done" if index < current else None,
        }
        for index, step in enumerate(ctx.guide.adoption.values())
    ]
    position = None if current is None else {"now": current + 1, "label": steps[current]["label"]}
    return ctx.render("journey.html", steps=steps, position=position)


def reader_paths(ctx: Context, _: str | None) -> str:
    here = posixpath.dirname(ctx.page.src_uri) or "."

    def step(path: str) -> dict[str, Any]:
        return {"title": ctx.site.title(path), "href": posixpath.relpath(path, here), "minutes": ctx.site.info(path).minutes}

    paths = [
        {
            "label": path["label"],
            "question": path["question"],
            "steps": [step(page) for page in path["steps"]],
            "end": {"label": path["end"]["label"], "href": posixpath.relpath(path["end"]["page"], here)},
        }
        for path in ctx.guide.reader_paths.values()
    ]
    return ctx.render("reader-paths.md", paths=paths)


def path_cards(ctx: Context, _: str | None) -> str:
    start = ctx.site.page_with("reader-paths")
    cards = [
        PathCard(
            icon=path.get("icon"),
            label=path["label"],
            question=path["question"],
            href=ctx.page.link(start, path["id"]),
        )
        for path in ctx.guide.reader_paths.values()
    ]
    return ctx.render("path-cards.html", cards=cards)


def hero(ctx: Context, _: str | None) -> str:
    if "hero" not in ctx.page.meta:
        raise GuideError("<!-- guide:hero --> needs hero: in the page front matter")
    hero = ctx.page.meta["hero"]

    def action(key: str) -> dict[str, str] | None:
        return {"label": hero[key]["label"], "href": ctx.page.link(hero[key]["page"])} if key in hero else None

    view = {
        "id": slug(hero["title"], "-"),
        "title": hero["title"],
        "promise": hero["promise"],
        "primary": action("primary"),
        "secondary": action("secondary"),
    }
    return ctx.render("hero.html", hero=view)


def hands_on(ctx: Context, _: str | None) -> str:
    risk = _page_risk(ctx, "hands-on")
    camps = ctx.guide.camps_for(risk["id"])
    labs = [camp for camp, lab in camps if lab]
    named = [camp for camp, lab in camps if not lab]
    state = "full" if labs else "partial" if named else "none"
    return ctx.render(
        "hands-on.html",
        state=state,
        camps=[camp_chip(camp) for camp in labs or named],
        site_url=ctx.guide.files["sherpa"]["site_url"],
    )


def next_steps(ctx: Context, _: str | None) -> str:
    risk = _page_risk(ctx, "next-steps")
    matrix_page = ctx.site.page_with("risk-matrix")
    crosswalk_page = ctx.site.page_with("crosswalk")
    pager = ctx.site.pager(ctx.page.src_uri)
    view = {
        # The pager under the page already links the previous and the next page, so their chips would only repeat it.
        "risks": [risk_chip(ctx, risk_id) for risk_id in risk["related"] if ctx.guide.risks[risk_id]["page"] not in pager],
        # Each label links the whole table its row comes from. risk-matrix is the id of the heading over the matrix.
        "matrix": {"href": ctx.page.link(matrix_page, "risk-matrix")},
        "crosswalk": {
            "href": ctx.page.link(crosswalk_page),
            "title": ctx.site.title(crosswalk_page),
            "ids": primary_items(ctx, risk),
        },
    }
    return ctx.render("next-steps.html", next_steps=view)


def seen_in_production(ctx: Context, _: str | None) -> str:
    risk = _page_risk(ctx, "seen-in-production")
    if not risk["incidents"]:
        raise GuideError(f"<!-- guide:seen-in-production -->: {risk['id']} lists no incidents in risks.yml")
    page = ctx.site.page_with("incidents")
    found = [ctx.guide.incidents[incident_id] for incident_id in risk["incidents"]]
    links = [
        {"href": ctx.page.link(page, incident["id"]), "title": incident["title"], "evidence": incident["evidence"]}
        for incident in found
    ]
    return ctx.render("seen.html", links=links)


def diagram(ctx: Context, name: str | None) -> str:
    if not name or not NAME.match(name):
        raise GuideError(f"<!-- guide:diagram {name or ''} -->: give a diagram name such as mcp03-attack")
    folder = ctx.docs_dir / DIAGRAMS
    manifest_file = folder / "manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else {}
    if name not in manifest:
        raise GuideError(f"no diagram {name!r} in {DIAGRAMS}/manifest.json; run node tools/diagrams/build.mjs")
    entry = manifest[name]
    if not entry.get("description", "").strip():
        raise GuideError(f"diagram {name!r} has an empty description in {DIAGRAMS}/manifest.json")
    view = {
        "name": name,
        "title": entry["title"],
        "description": entry["description"],
        "wide": Markup(_svg(folder / f"{name}.svg")),
        "narrow": Markup(_svg(folder / f"{name}.narrow.svg")),
        "href": ctx.page.link(f"{DIAGRAMS}/{name}.svg"),
    }
    return ctx.render("diagram.html", diagram=view)


def _svg(path: Path) -> str:
    if not path.is_file():
        raise GuideError(f"{DIAGRAMS}/{path.name} is missing; run node tools/diagrams/build.mjs")
    text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", path.read_text(encoding="utf-8"))
    if not text.startswith("<svg"):
        raise GuideError(f"{DIAGRAMS}/{path.name} does not start with an <svg> element")
    return text.strip()


@dataclass(frozen=True)
class Marker:
    render: Callable[[Context, str | None], str]
    markdown: bool = False
    takes_name: bool = False


MARKERS: dict[str, Marker] = {
    "risk-grid": Marker(risk_grid),
    "risk-matrix": Marker(risk_matrix),
    "coverage-legend": Marker(coverage_legend),
    "service-catalog": Marker(service_catalog, markdown=True),
    "crosswalk": Marker(crosswalk),
    "incidents": Marker(incidents, markdown=True),
    "camp-map": Marker(camp_map),
    "journey": Marker(journey),
    "reader-paths": Marker(reader_paths, markdown=True),
    "hands-on": Marker(hands_on),
    "next-steps": Marker(next_steps),
    "seen-in-production": Marker(seen_in_production),
    "diagram": Marker(diagram, takes_name=True),
    "hero": Marker(hero),
    "path-cards": Marker(path_cards),
}


def banner_kind(src_uri: str, meta: Mapping[str, Any]) -> str:
    if "risk" in meta:
        return "risk"
    if "journey" in meta:
        return "adoption"
    folder = src_uri.split("/")[0] if "/" in src_uri else ""
    return BANNER_KINDS_BY_FOLDER.get(folder, "hub")


def banner(ctx: Context, h1: str) -> str:
    meta = ctx.page.meta
    risk = ctx.guide.risks[meta["risk"]] if "risk" in meta else None
    risk_view = None
    if risk is not None:
        risk_view = {
            "coverage": coverage_badge(ctx, risk, element_id=risk["legacy_coverage_slug"]),
            "owasp_id": risk["owasp_id"],
            "also_known_as": risk.get("also_known_as", []),
            "services": [service_chip(ctx, service_id) for service_id in risk["services"]],
            "spec_version": ctx.guide.files["risks"].get("spec_version"),
        }
    view = {
        "kind": banner_kind(ctx.page.src_uri, meta),
        "eyebrow": meta.get("eyebrow") or ctx.page.section,
        "h1": Markup(h1),
        "summary": risk["summary"] if risk else meta.get("summary"),
        "icon": risk["icon"] if risk else meta.get("icon"),
        "risk": risk_view,
    }
    return ctx.render("banner.html", banner=view)
