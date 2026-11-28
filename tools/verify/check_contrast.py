"""Check WCAG AA contrast for the guide's color tokens in the light and dark schemes.

Reads docs/stylesheets/guide/tokens.css and the theme's palette (the :root and .dark custom properties in
mkdocs-shadcn's css/base.css, which the guide's tokens resolve to), and checks every pair declared in PAIRS (text
4.5:1, large text 3:1, non-text UI 3:1) and every badge border against each background a badge sits on (3:1), in
both schemes. A pair names colors with CSS expressions over the tokens: var(--x) or --x, #hex, rgb(r g b / a),
oklch(L C H / a), color-mix(in srgb, A p%, B), transparent, and "A over B" for a translucent color drawn on B.
Translucent results are composited over --guide-bg. An unknown token or expression fails the check.

Usage: python tools/verify/check_contrast.py [--tokens docs/stylesheets/guide/tokens.css] [--theme BASE_CSS] [--verbose]
"""

from __future__ import annotations

import argparse
import importlib.util
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOKENS = REPO / "docs" / "stylesheets" / "guide" / "tokens.css"

TEXT, LARGE, UI = 4.5, 3.0, 3.0

# Surfaces that text and badges sit on, as the stylesheets draw them.
ATTACK_BG = "color-mix(in srgb, var(--guide-risk-surface) 55%, var(--guide-bg))"
SPEC_BG = "color-mix(in srgb, var(--g-adm-spec) var(--g-adm-tint), var(--guide-bg))"
WARNING_BG = "color-mix(in srgb, var(--g-adm-warning) var(--g-adm-tint), var(--guide-bg))"
SHERPA_BG = "color-mix(in srgb, var(--guide-sherpa) 9%, var(--guide-bg))"
BANNER_LIGHT_END = "var(--guide-banner-to)"
BANNER_DARK_END = "var(--guide-banner-from)"
# Every card (the home page's path and risk cards, the journey stepper, incident and service cards, the next-page
# card, and the coverage legend) draws --guide-card-surface, which the dark scheme sinks toward the page (on the
# light page the card and the page are both white).
CARD_BG = "--guide-card-surface"
# The journey stepper draws a step's bar on its card: the accent for a step that is done or current, a faint accent
# for a step still to come.
UPCOMING_STEP_BAR = "color-mix(in srgb, var(--guide-accent) 20%, transparent) over var(--guide-card-surface)"
# The coverage dot in a risk card's footer, and the screen behind a home card's icon, its glow turned full up, at the
# screen's lit end and at its shaded end.
COVERAGE_DOT = "color-mix(in srgb, var(--guide-cov-{}) 76%, var(--guide-muted))"
SCREEN_LIT = "var(--guide-screen-glow) over var(--guide-screen-lit)"
SCREEN_SHADE = "var(--guide-screen-glow) over var(--guide-screen-shade)"
# A hover card's border, drawn between the card and the page under it, and the dotted underline of a term that opens
# one (components-a.css).
HOVER_CARD_BORDER = "color-mix(in srgb, var(--guide-muted) var(--guide-hovercard-edge), var(--popover))"
TERM_UNDERLINE = "color-mix(in srgb, var(--guide-muted) 70%, var(--guide-bg))"

# (what, foreground, background, minimum ratio). Both schemes run every row.
PAIRS: list[tuple[str, str, str, float]] = [
    ("body text", "--guide-fg", "--guide-bg", TEXT),
    ("secondary text", "--guide-muted", "--guide-bg", TEXT),
    ("secondary text on a surface", "--guide-muted", "--guide-surface", TEXT),
    ("text on a surface (chips, table headers)", "--guide-fg", "--guide-surface", TEXT),
    ("text on a details block", "--guide-fg", "--guide-card", TEXT),
    ("secondary text on a details block", "--guide-muted", "--guide-card", TEXT),
    ("text on a card (coverage legend, incident, service)", "--guide-fg", CARD_BG, TEXT),
    ("secondary text on a card", "--guide-muted", CARD_BG, TEXT),
    ("next-page card title", "--guide-fg", CARD_BG, TEXT),
    ("next-page card label and summary", "--guide-muted", CARD_BG, TEXT),
    ("home card title", "--guide-fg", CARD_BG, TEXT),
    ("home card summary or question", "--guide-muted", CARD_BG, TEXT),
    ("risk card id", "--guide-muted", CARD_BG, TEXT),
    ("risk card coverage label", "--guide-muted", CARD_BG, TEXT),
    ("risk card dot, full coverage", COVERAGE_DOT.format("full"), CARD_BG, UI),
    ("risk card dot, partial coverage", COVERAGE_DOT.format("partial"), CARD_BG, UI),
    ("risk card dot, new guidance", COVERAGE_DOT.format("new"), CARD_BG, UI),
    ("home card icon on the screen's lit end", "--dg-accent", SCREEN_LIT, UI),
    ("home card icon on the screen's shaded end", "--dg-accent", SCREEN_SHADE, UI),
    ("focus ring around a home card", "--guide-focus", CARD_BG, UI),
    ("link", "--guide-accent", "--guide-bg", TEXT),
    ("link on a table row hover", "--guide-accent", "--guide-surface-2", TEXT),
    ("link in an attack scenario", "--guide-accent", ATTACK_BG, TEXT),
    ("text in an attack scenario", "--guide-fg", ATTACK_BG, TEXT),
    ("link in a spec note", "--guide-accent", SPEC_BG, TEXT),
    ("link in a warning", "--guide-accent", WARNING_BG, TEXT),
    ("risk id on a chip", "--guide-risk", "--guide-surface", TEXT),
    ("primary button and Continue", "--guide-accent-fg", "--guide-accent", TEXT),
    ("primary button, hover", "--guide-accent-fg", "color-mix(in srgb, var(--guide-accent) 80%, transparent)", TEXT),
    ("current navigation item on phones", "--guide-accent", "--guide-accent-surface", TEXT),
    ("Sherpa callout title", "--guide-sherpa-ink", SHERPA_BG, TEXT),
    ("Sherpa callout text", "--guide-muted", SHERPA_BG, TEXT),
    ("search highlight", "--guide-accent", "--guide-bg", TEXT),
    ("code text", "--guide-fg", "--g-code-bg", TEXT),
    ("code comment and punctuation", "--guide-muted", "--g-code-bg", TEXT),
    ("code keyword", "--g-code-keyword", "--g-code-bg", TEXT),
    ("code string", "--g-code-string", "--g-code-bg", TEXT),
    ("code function", "--g-code-function", "--g-code-bg", TEXT),
    ("code number", "--g-code-number", "--g-code-bg", TEXT),
    ("code special", "--g-code-special", "--g-code-bg", TEXT),
    ("specification bar text at its navy end", "--guide-specbar-fg", "--guide-specbar-from", TEXT),
    ("specification bar text at its lightest, the orchid stop past the text", "--guide-specbar-fg", "--guide-specbar-orchid", TEXT),
    (
        "specification bar separator at the orchid stop",
        "color-mix(in srgb, var(--guide-specbar-fg) 90%, transparent) over var(--guide-specbar-orchid)",
        "--guide-specbar-orchid",
        TEXT,
    ),
    ("focus ring on the specification bar link at the orchid stop", "#ffffff", "--guide-specbar-orchid", UI),
    ("specification bar dismiss icon and focus ring on the solid pink end", "--guide-specbar-ink", "--guide-specbar-to", TEXT),
    ("banner title", "--guide-banner-fg", BANNER_LIGHT_END, LARGE),
    ("banner summary", "rgb(255 255 255 / 0.86) over var(--guide-banner-to)", BANNER_LIGHT_END, TEXT),
    ("banner eyebrow", "rgb(255 255 255 / 0.92) over var(--guide-banner-to)", BANNER_LIGHT_END, TEXT),
    ("banner chip", "#ffffff", "rgb(255 255 255 / 0.08) over var(--guide-banner-to)", TEXT),
    ("banner badge", "#ffffff", "rgb(255 255 255 / 0.12) over var(--guide-banner-to)", TEXT),
    ("banner meta text", "rgb(255 255 255 / 0.86) over var(--guide-banner-to)", BANNER_LIGHT_END, TEXT),
    ("hero primary button", "--guide-banner-from", "#ffffff", TEXT),
    ("hero primary button, hover and focus", "--guide-banner-from", "rgb(255 255 255 / 0.9) over var(--guide-banner-from)", TEXT),
    ("hero outline button", "#ffffff", BANNER_LIGHT_END, TEXT),
    ("hero outline button, hover and focus", "#ffffff", "rgb(255 255 255 / 0.1) over var(--guide-banner-to)", TEXT),
    ("page tool icon in the hero", "rgb(255 255 255 / 0.86) over var(--guide-banner-to)", BANNER_LIGHT_END, UI),
    ("copy status beside the page tools", "#ffffff", "--guide-banner-from", TEXT),
    ("focus ring on the hero and banners", "#ffffff", BANNER_LIGHT_END, UI),
    ("diagram neutral name", "--dg-fg", "--dg-surface", TEXT),
    ("diagram neutral sublabel", "--dg-muted", "--dg-surface", TEXT),
    ("diagram control name", "--dg-accent", "--dg-accent-surface", TEXT),
    ("diagram control sublabel", "--dg-accent-sub", "--dg-accent-surface", TEXT),
    ("diagram attacker text", "--dg-risk", "--dg-risk-surface", TEXT),
    ("diagram legend text", "--dg-muted", "--guide-bg", TEXT),
    ("diagram group or trust zone label", "--dg-muted", "--dg-zone", TEXT),
    ("diagram VNet or subnet label", "--dg-accent-sub", "--dg-vnet-fill", TEXT),
    ("diagram flow edge label on canvas", "--dg-flow-label", "--guide-bg", TEXT),
    ("diagram flow edge label on zone", "--dg-flow-label", "--dg-zone", TEXT),
    ("diagram flow edge label on VNet", "--dg-flow-label", "--dg-vnet-fill", TEXT),
    ("diagram control edge label on canvas", "--dg-accent", "--guide-bg", TEXT),
    ("diagram control edge label on zone", "--dg-accent", "--dg-zone", TEXT),
    ("diagram control edge label on VNet", "--dg-accent", "--dg-vnet-fill", TEXT),
    ("diagram telemetry edge label on canvas", "--dg-amber", "--guide-bg", TEXT),
    ("diagram telemetry edge label on zone", "--dg-amber", "--dg-zone", TEXT),
    ("diagram telemetry edge label on VNet", "--dg-amber", "--dg-vnet-fill", TEXT),
    ("diagram attack edge label on canvas", "--dg-risk", "--guide-bg", TEXT),
    ("diagram attack edge label on zone", "--dg-risk", "--dg-zone", TEXT),
    ("diagram step numeral", "--dg-on-risk", "--dg-risk-strong", TEXT),
    ("diagram flow line on canvas", "--dg-line", "--guide-bg", UI),
    ("diagram flow line on zone", "--dg-line", "--dg-zone", UI),
    ("diagram flow line on VNet", "--dg-line", "--dg-vnet-fill", UI),
    ("diagram control line on canvas", "--dg-accent-line", "--guide-bg", UI),
    ("diagram control line on zone", "--dg-accent-line", "--dg-zone", UI),
    ("diagram control line on VNet", "--dg-accent-line", "--dg-vnet-fill", UI),
    ("diagram telemetry line on canvas", "--dg-amber-line", "--guide-bg", UI),
    ("diagram telemetry line on zone", "--dg-amber-line", "--dg-zone", UI),
    ("diagram telemetry line on VNet", "--dg-amber-line", "--dg-vnet-fill", UI),
    ("diagram attack line on canvas", "--dg-risk", "--guide-bg", UI),
    ("diagram attack line on zone", "--dg-risk", "--dg-zone", UI),
    ("diagram group or trust border on canvas", "--dg-zone-line", "--guide-bg", UI),
    ("diagram group or trust border on zone", "--dg-zone-line", "--dg-zone", UI),
    ("diagram VNet or subnet border on canvas", "--dg-vnet-line", "--guide-bg", UI),
    ("diagram VNet or subnet border on VNet", "--dg-vnet-line", "--dg-vnet-fill", UI),
    ("diagram control top bar start", "--dg-grad-from", "--dg-accent-surface", UI),
    ("diagram control top bar end", "--dg-grad-to", "--dg-accent-surface", UI),
    ("diagram data cylinder line on tile", "--dg-data-line", "--dg-surface", UI),
    ("diagram data cylinder line on canvas", "--dg-data-line", "--guide-bg", UI),
    ("diagram actor border on tile", "--dg-data-line", "--dg-surface", UI),
    ("diagram actor border on canvas", "--dg-data-line", "--guide-bg", UI),
    ("diagram actor border on zone", "--dg-data-line", "--dg-zone", UI),
    ("diagram actor border on VNet", "--dg-data-line", "--dg-vnet-fill", UI),
    ("focus ring", "--guide-focus", "--guide-bg", UI),
    ("focus ring on a surface", "--guide-focus", "--guide-surface", UI),
    ("journey current step label", "--guide-accent", CARD_BG, TEXT),
    ("journey bar of a done or current step on the card", "--guide-accent", CARD_BG, UI),
    ("journey bar of a done or current step beside an upcoming step's bar", "--guide-accent", UPCOMING_STEP_BAR, UI),
    ("checklist box border", "color-mix(in srgb, var(--guide-muted) 75%, var(--guide-bg))", "--guide-bg", UI),
    ("checklist box border under a fine pointer", "--guide-fg", "--guide-bg", UI),
    ("ticked checklist box", "--guide-accent", "--guide-bg", UI),
    ("tick in a checklist box", "--guide-accent-fg", "--guide-accent", UI),
    ("ticked checklist item text and links", "--guide-muted", "--guide-bg", TEXT),
    ("code in a ticked checklist item", "--guide-muted", "--g-code-bg", TEXT),
    ("checklist progress count", "--guide-muted", "--guide-bg", TEXT),
    ("checklist reset button, hovered", "--guide-fg", "--guide-surface", TEXT),
    ("hover card text", "--popover-foreground", "--popover", TEXT),
    ("hover card border on the page", HOVER_CARD_BORDER, "--guide-bg", UI),
    ("hover card border on the card", HOVER_CARD_BORDER, "--popover", UI),
    ("hover card term underline", TERM_UNDERLINE, "--guide-bg", UI),
    ("hover card term underline on a card", TERM_UNDERLINE, CARD_BG, UI),
]

# Every badge kind: text on its own tint and on the deeper tint of a status badge whose hover card is open, and its
# border on each background.
BADGES = {
    "full": "--guide-cov-full",
    "partial": "--guide-cov-partial",
    "new": "--guide-cov-new",
    "ga": "--guide-status-ga",
    "preview": "--guide-status-preview",
    "unverified": "--guide-status-unverified",
    "unavailable": "--guide-status-unavailable",
}
BADGE_FILL = "color-mix(in srgb, {color} 10%, var(--guide-bg))"
BADGE_OPEN_FILL = "color-mix(in srgb, {color} 18%, var(--guide-bg))"
BADGE_BACKGROUNDS = {
    "page": "--guide-bg",
    "card": CARD_BG,
    "table row hover": "--guide-surface-2",
    "surface": "--guide-surface",
    "attack scenario": ATTACK_BG,
}

# shadcn keys the dark scheme on a dark class on <html>; the light values sit on :root.
SCHEMES = {"light": ":root", "dark": ".dark"}

COMMENT = re.compile(r"/\*.*?\*/", re.S)
BLOCK = re.compile(r"([^{}]+)\{([^{}]*)\}")
DECLARATION = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);")
HEX = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
RGB = re.compile(r"^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)\s*(?:[/,]\s*([\d.]+%?))?\s*\)$")
OKLCH = re.compile(r"^oklch\(\s*([\d.]+%?|none)\s+([\d.]+%?|none)\s+([\d.]+(?:deg)?|none)\s*(?:/\s*([\d.]+%?))?\s*\)$")
VAR = re.compile(r"^var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)$")
MIX = re.compile(r"^color-mix\(\s*in srgb\s*,(.+)\)$")


def theme_css() -> Path | None:
    """mkdocs-shadcn's compiled stylesheet, which declares the palette on :root and .dark."""
    spec = importlib.util.find_spec("shadcn")
    if spec is None or not spec.submodule_search_locations:
        return None
    return Path(next(iter(spec.submodule_search_locations))) / "css" / "base.css"


class ContrastError(Exception):
    pass


@dataclass(frozen=True)
class Color:
    r: float
    g: float
    b: float
    a: float = 1.0

    def over(self, below: Color) -> Color:
        a = self.a + below.a * (1 - self.a)
        if a == 0:
            return Color(0, 0, 0, 0)
        mix = lambda top, bottom: (top * self.a + bottom * below.a * (1 - self.a)) / a  # noqa: E731
        return Color(mix(self.r, below.r), mix(self.g, below.g), mix(self.b, below.b), a)

    def luminance(self) -> float:
        def linear(channel: float) -> float:
            c = channel / 255
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        return 0.2126 * linear(self.r) + 0.7152 * linear(self.g) + 0.0722 * linear(self.b)

    def hex(self) -> str:
        return "#" + "".join(f"{round(c):02x}" for c in (self.r, self.g, self.b)) + ("" if self.a >= 1 else f"/{self.a:.2f}")


def read_layers(css: str) -> dict[str, list[dict[str, str]]]:
    """For each scheme, the custom properties set on the root element, then those set on the body."""
    root: dict[str, str] = {}
    body: dict[str, dict[str, str]] = {scheme: {} for scheme in SCHEMES}
    for selector_list, body_text in BLOCK.findall(COMMENT.sub("", css)):
        selectors = {s.strip() for s in selector_list.split(",")}
        # Minified CSS drops the semicolon after a block's last declaration.
        declarations = dict(DECLARATION.findall(body_text + ";"))
        if ":root" in selectors:
            root.update(declarations)
        for scheme, attribute in SCHEMES.items():
            if attribute in selectors:
                body[scheme].update(declarations)
    return {scheme: [root, body[scheme]] for scheme in SCHEMES}


def split_top(text: str, separator: str = ",") -> list[str]:
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        depth += ch == "("
        depth -= ch == ")"
        if ch == separator and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return [p.strip() for p in parts]


class Scheme:
    def __init__(self, name: str, layers: list[dict[str, str]]):
        self.name = name
        self.values: dict[str, str] = {}
        for layer in layers:
            self.values.update(layer)

    def token(self, name: str, seen: tuple[str, ...] = ()) -> Color:
        if name in seen:
            raise ContrastError(f"{name} refers to itself through {' -> '.join(seen)}")
        if name not in self.values:
            raise ContrastError(f"no token {name} in the {self.name} scheme")
        return self.color(self.values[name], seen + (name,))

    def color(self, expression: str, seen: tuple[str, ...] = ()) -> Color:
        text = expression.strip()
        if " over " in text:
            top, _, bottom = text.partition(" over ")
            return self.color(top, seen).over(self.color(bottom, seen))
        if text.startswith("--"):
            return self.token(text, seen)
        if text == "transparent":
            return Color(0, 0, 0, 0)
        if match := HEX.match(text):
            digits = match[1] if len(match[1]) == 6 else "".join(c * 2 for c in match[1])
            return Color(*(int(digits[i : i + 2], 16) for i in (0, 2, 4)))
        if match := RGB.match(text):
            alpha = match[4] or "1"
            a = float(alpha[:-1]) / 100 if alpha.endswith("%") else float(alpha)
            return Color(float(match[1]), float(match[2]), float(match[3]), a)
        if match := OKLCH.match(text):
            return oklch(*match.groups())
        if match := VAR.match(text):
            return self.token(match[1], seen) if match[1] in self.values or not match[2] else self.color(match[2], seen)
        if match := MIX.match(text):
            return self.mix(match[1], seen)
        raise ContrastError(f"cannot read the color {text!r} in the {self.name} scheme")

    def mix(self, arguments: str, seen: tuple[str, ...]) -> Color:
        """color-mix(in srgb, ...) with premultiplied alpha, as browsers compute it."""
        parts = split_top(arguments)
        if len(parts) != 2:
            raise ContrastError(f"color-mix needs two colors: {arguments!r}")
        colors, weights = [], []
        for part in parts:
            # A percentage may come from a token, as in color-mix(in srgb, A var(--tint), B).
            part = re.sub(r"\s+var\(\s*(--[\w-]+)\s*\)$", lambda m: " " + self.values.get(m[1], m[0]), part.strip())
            match = re.match(r"^(.*?)(?:\s+([\d.]+)%)?$", part)
            colors.append(self.color(match[1], seen))
            weights.append(float(match[2]) / 100 if match[2] else None)
        p1, p2 = weights
        if p1 is None and p2 is None:
            p1 = p2 = 0.5
        elif p1 is None:
            p1 = 1 - p2
        elif p2 is None:
            p2 = 1 - p1
        c1, c2 = colors
        a = c1.a * p1 + c2.a * p2
        if a == 0:
            return Color(0, 0, 0, 0)
        channel = lambda x, y: (x * c1.a * p1 + y * c2.a * p2) / a  # noqa: E731
        return Color(channel(c1.r, c2.r), channel(c1.g, c2.g), channel(c1.b, c2.b), min(a, 1.0))

    def solid(self, expression: str, below: Color | None = None) -> Color:
        color = self.color(expression)
        if color.a < 1:
            color = color.over(below or self.token("--guide-bg"))
        return color


def oklch(lightness: str, chroma: str, hue: str, alpha: str | None) -> Color:
    """An sRGB color from CSS oklch() arguments (CSS Color 4), clipped to the sRGB gamut."""
    number = lambda text, percent_of: 0.0 if text == "none" else (  # noqa: E731
        float(text[:-1]) / 100 * percent_of if text.endswith("%") else float(text.removesuffix("deg")))
    lum, chr_, hue_deg = number(lightness, 1), number(chroma, 0.4), number(hue, 1)
    a_, b_ = chr_ * math.cos(math.radians(hue_deg)), chr_ * math.sin(math.radians(hue_deg))
    l_ = (lum + 0.3963377774 * a_ + 0.2158037573 * b_) ** 3
    m_ = (lum - 0.1055613458 * a_ - 0.0638541728 * b_) ** 3
    s_ = (lum - 0.0894841775 * a_ - 1.2914855480 * b_) ** 3
    linear = (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )
    encode = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055  # noqa: E731
    r, g, b = (min(max(encode(min(max(c, 0.0), 1.0)), 0.0), 1.0) * 255 for c in linear)
    a = 1.0 if alpha is None else number(alpha, 1) if alpha.endswith("%") else float(alpha)
    return Color(r, g, b, a)


def ratio(fg: Color, bg: Color) -> float:
    light, dark = sorted((fg.luminance(), bg.luminance()), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def checks() -> list[tuple[str, str, str, float]]:
    rows = list(PAIRS)
    for kind, color in BADGES.items():
        fill = BADGE_FILL.format(color=f"var({color})")
        rows.append((f"{kind} badge text", color, fill, TEXT))
        rows.append((f"{kind} badge text with its hover card open", color, BADGE_OPEN_FILL.format(color=f"var({color})"), TEXT))
        for where, background in BADGE_BACKGROUNDS.items():
            rows.append((f"{kind} badge border on the {where}", color, background, UI))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Check WCAG AA contrast of the color tokens in both schemes.")
    parser.add_argument("--tokens", type=Path, default=TOKENS)
    parser.add_argument("--theme", type=Path, default=theme_css(), help="the theme's css/base.css (default: installed)")
    parser.add_argument("--verbose", action="store_true", help="print every pair, not only failures")
    args = parser.parse_args()
    if args.theme is None or not args.theme.is_file():
        print("FAIL: mkdocs-shadcn's css/base.css was not found; install requirements-docs.txt or pass --theme")
        return 1

    # The theme's palette sits in a cascade layer, and the guide's unlayered tokens win over any layered value,
    # so the tokens apply after the theme's light and dark values.
    theme = read_layers(args.theme.read_text(encoding="utf-8"))
    tokens = read_layers(args.tokens.read_text(encoding="utf-8"))
    layers = {name: theme[name] + tokens[name] for name in SCHEMES}
    rows = checks()
    failures, lowest = [], {}
    for name, scheme_layers in layers.items():
        scheme = Scheme(name, scheme_layers)
        for what, fg_expr, bg_expr, minimum in rows:
            try:
                bg = scheme.solid(bg_expr)
                fg = scheme.solid(fg_expr, below=bg)
            except ContrastError as error:
                failures.append(f"{name}: {what}: {error}")
                continue
            value = ratio(fg, bg)
            line = f"{name:<5} {value:5.2f}:1 (needs {minimum:.1f}) {what}: {fg.hex()} on {bg.hex()}"
            if value < minimum:
                failures.append(line)
            elif args.verbose:
                print(f"  ok    {line}")
            if minimum not in lowest or value < lowest[minimum][0]:
                lowest[minimum] = (value, f"{name} {what}")

    for failure in failures:
        print(f"  FAIL  {failure}")
    total = len(rows) * len(layers)
    margins = ", ".join(f"lowest {value:.2f}:1 against {minimum:.1f} ({where})" for minimum, (value, where) in sorted(lowest.items()))
    print(f"{'FAIL' if failures else 'PASS'}: {total - len(failures)} of {total} color pairs meet WCAG AA in {len(layers)} schemes; {margins}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
