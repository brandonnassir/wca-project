"""
One-off helper: freeze the January 2026 dashboard into a page that needs no server.

The original was a Dash app, which only works while a Python server is running.
This script asks the running app for every view it can show (4 factors, their
"view by" choices, and 4 outcomes), saves the answers, and writes
archive/2026-01/saved-copy/index.html, which replays them with a few lines of script.

What is kept exactly: the layout, the styles, the text, every number and every
chart, as the app produced them.
What changed, because it had to: the street-map background (its provider now
requires a key), the dropdown (now the browser's own), and the hover notes on
the "i" icons (now plain browser tooltips). A banner at the top says the page
is an archive.

To run it again:
    cd archive/2026-01/dash && gunicorn -b 127.0.0.1:8097 application:application
    python archive/2026-01/saved-copy/how-it-was-made/freeze_original.py            (in another terminal)

Needs the packages in archive/2026-01/dash/requirements.txt (on Python 3.11 or
older) plus requests.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[4]              # the top of the repo
APP = "http://127.0.0.1:8097"
OLD = ROOT / "archive" / "2026-01" / "dash"
OUT = ROOT / "archive" / "2026-01" / "saved-copy"       # kept in the repo, not part of the live site

UNITLESS = {"opacity", "zIndex", "flex", "flexGrow", "flexShrink", "fontWeight", "lineHeight", "order"}


# --------------------------------------------------------------------------
# Dash describes a page as nested components. Turn that into plain HTML.
# --------------------------------------------------------------------------
def css(style: dict | None) -> str:
    if not style:
        return ""
    parts = []
    for key, value in style.items():
        name = re.sub(r"[A-Z]", lambda m: "-" + m.group(0).lower(), key)
        if isinstance(value, (int, float)) and key not in UNITLESS:
            value = f"{value}px"
        parts.append(f"{name}:{value}")
    return ";".join(parts)


def attrs(props: dict, extra: str = "") -> str:
    out = []
    if props.get("id"):
        out.append(f'id="{html.escape(str(props["id"]))}"')
    if props.get("className"):
        out.append(f'class="{html.escape(props["className"])}"')
    if props.get("style"):
        out.append(f'style="{html.escape(css(props["style"]))}"')
    return (" " + " ".join(out) if out else "") + extra


tooltips: dict[str, str] = {}


def to_html(node) -> str:
    if node is None:
        return ""
    if isinstance(node, (str, int, float)):
        return html.escape(str(node))
    if isinstance(node, list):
        return "".join(to_html(n) for n in node)
    kind, props = node["type"], node["props"]
    if kind == "Store":
        return ""
    if kind == "Tooltip":                                   # becomes a browser tooltip on its target
        tooltips[props["target"]] = props["children"]
        return ""
    if kind == "Graph":
        return f'<div{attrs(props)}><div class="js-plotly-plot" style="height:100%;width:100%"></div></div>'
    if kind == "Dropdown":
        return (f'<div class="dash-dropdown" style="{html.escape(css(props.get("style")))}">'
                f'<select id="{props["id"]}" class="frozen-select" aria-label="View by"></select></div>')
    if kind == "RadioItems":
        value = props["options"][0]["value"]
        return (f'<span style="{html.escape(css(props.get("style")))}">'
                f'<input type="radio" name="outcome" id="{props["id"]}" value="{value}"></span>')
    tag = kind.lower()
    return f"<{tag}{attrs(props)}>{to_html(props.get('children'))}</{tag}>"


# --------------------------------------------------------------------------
# Ask the running app for each view
# --------------------------------------------------------------------------
def call(output: str, outputs: list[tuple[str, str]], inputs: list[tuple[str, str, object]]):
    body = {"output": output, "outputs": [{"id": i, "property": p} for i, p in outputs],
            "inputs": [{"id": i, "property": p, "value": v} for i, p, v in inputs],
            "changedPropIds": [f"{inputs[0][0]}.{inputs[0][1]}"]}
    reply = requests.post(f"{APP}/_dash-update-component", json=body, timeout=60)
    reply.raise_for_status()
    return reply.json()["response"]


def main() -> None:
    layout = requests.get(f"{APP}/_dash-layout", timeout=60).json()
    body = to_html(layout)

    import importlib.util
    spec = importlib.util.spec_from_file_location("old_app", OLD / "application.py")
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)                            # only to read its lists of factors and outcomes

    snap = {"factors": {}, "maps": {}, "charts": {}, "tooltips": None, "tab_colors": old.FACTOR_TAB_COLORS}
    for f_key, factor in old.FACTORS.items():
        snap["factors"][f_key] = {"default": factor["column"], "columns": factor["columns"]}
        for column in factor["columns"]:
            r = call("..choropleth-map.figure...map-title.children...legend-container.children...quick-stats.children...insight-card.children..",
                     [("choropleth-map", "figure"), ("map-title", "children"), ("legend-container", "children"),
                      ("quick-stats", "children"), ("insight-card", "children")],
                     [("factor-tabs", "data", f_key), ("column-selector", "value", column["value"])])
            figure = r["choropleth-map"]["figure"]
            figure["data"][0].pop("geojson")                # stored once, below
            figure["layout"]["mapbox"]["style"] = "white-bg"   # the street map now needs a key from its provider
            snap["maps"][f"{f_key}|{column['value']}"] = {
                "figure": figure, "title": r["map-title"]["children"], "legend": to_html(r["legend-container"]["children"]),
                "quick": to_html(r["quick-stats"]["children"]), "insight": to_html(r["insight-card"]["children"])}
        for o_key in old.OUTCOMES:
            r = call("..scatter-plot.figure...stats-cards.children..", [("scatter-plot", "figure"), ("stats-cards", "children")],
                     [("factor-tabs", "data", f_key), ("outcome-selector", "data", o_key)])
            snap["charts"][f"{f_key}|{o_key}"] = {"figure": r["scatter-plot"]["figure"], "cards": to_html(r["stats-cards"]["children"])}
    snap["tooltips"] = tooltips
    snap["geojson"] = json.loads((ROOT / "data" / "raw" / "map" / "original_towns.geojson").read_text())   # from make_map.py

    OUT.mkdir(parents=True, exist_ok=True)
    import dash
    shutil.copy(Path(dash.__file__).parent / "dcc" / "plotly.min.js", OUT / "plotly.min.js")     # the chart library that shipped with the app
    # bootstrap.min.css in that folder is Bootstrap 5.3.1 (MIT license), the style file the app loaded from a CDN. It is kept
    # beside the page so the archived copy needs nothing from the old server or from anyone else's.
    styles = (OLD / "assets" / "styles.css").read_text(encoding="utf-8")
    page = (Path(__file__).parent / "freeze_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__STYLES__*/", styles).replace("<!--__BODY__-->", body)
    page = page.replace("/*__SNAPSHOT__*/null", json.dumps(snap, separators=(",", ":")).replace("</", "<\\/"))
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {OUT / 'index.html'} ({(OUT / 'index.html').stat().st_size / 1000:.0f} KB), "
          f"{len(snap['maps'])} map views and {len(snap['charts'])} chart views.")


if __name__ == "__main__":
    main()
