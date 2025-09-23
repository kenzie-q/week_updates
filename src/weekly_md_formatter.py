#!/usr/bin/env python3
"""
weekly_md_formatter.py
----------------------
Turn your rough weekly notes (Markdown) into a polished, copy-pasteable weekly update in Markdown.
- Parses your sections, normalizes bullets, resolves @mentions from a mapping,
  computes the "Week of" date (Monday), and writes a clean output file.
- No Slack dependencies; safe for strict environments.
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
import re
from typing import Dict, List, Tuple

DEFAULT_SECTIONS = [
    "Top Wins",
    "Key Metrics",
    "In Flight",
    "Risks / Asks",
    "Next Week",
    "Shout-outs",
]

def start_of_week(date: dt.date, week_start: int = 0) -> dt.date:
    delta = (date.weekday() - week_start) % 7
    return date - dt.timedelta(days=delta)

def parse_title_week(md: str) -> Tuple[str, dt.date]:
    m = re.search(r"^#\s+(.*)$", md, flags=re.MULTILINE)
    title = m.group(1).strip() if m else ""
    dmatch = re.search(r"(\d{4}-\d{2}-\d{2})", title)
    if dmatch:
        try:
            d = dt.date.fromisoformat(dmatch.group(1))
            return title, start_of_week(d)
        except ValueError:
            pass
    today = dt.date.today()
    sow = start_of_week(today, 0)
    if not title:
        title = f"Week of {sow.isoformat()}"
    return title, sow

def parse_sections(md: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {}
    current = None
    for raw in md.splitlines():
        line = raw.rstrip()
        h2 = re.match(r"^##\s+(.*)$", line.strip())
        if h2:
            current = h2.group(1).strip()
            sections.setdefault(current, [])
            continue
        if current:
            if line.strip().startswith(("- ", "* ")):
                sections[current].append(line.strip()[2:].strip())
            elif line.strip() and not line.strip().startswith("#"):
                sections[current].append(line.strip())
    return sections

def normalize_bullets(items):
    norm = []
    for it in items:
        t = " ".join(it.split())
        norm.append(t)
    return norm

def resolve_mentions(text: str, people_map: Dict[str, str]) -> str:
    def repl(m):
        alias = m.group(1)
        return "@" + people_map.get(alias, alias)
    return re.sub(r"@([A-Za-z0-9._-]+)", repl, text)

def render_section(name: str, items):
    if not items:
        return ""
    bullets = "\n".join(f"- {i}" for i in items)
    return f"## {name}\n{bullets}\n"

def build_markdown(title, week_of, ordered_sections, sections, people_map):
    header = f"# {title}\n\n*Week of {week_of.isoformat()}*\n\n"
    body_parts = []
    for sec in ordered_sections:
        if sec in sections and sections[sec]:
            items = normalize_bullets(sections[sec])
            items = [resolve_mentions(x, people_map) for x in items]
            body_parts.append(render_section(sec, items))
    for sec, items in sections.items():
        if sec not in ordered_sections and items:
            items = normalize_bullets(items)
            items = [resolve_mentions(x, people_map) for x in items]
            body_parts.append(render_section(sec, items))
    return header + "\n".join(bp for bp in body_parts if bp.strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", required=True)
    ap.add_argument("--out", dest="outfile", required=True)
    ap.add_argument("--sections", default="Top Wins,Key Metrics,In Flight,Risks / Asks,Next Week,Shout-outs")
    ap.add_argument("--people-map", dest="people_map", default=None)
    ap.add_argument("--week-start", type=int, default=0)
    args = ap.parse_args()

    with open(args.infile, "r", encoding="utf-8") as f:
        raw = f.read()

    title, sow = parse_title_week(raw)
    ordered_sections = [s.strip() for s in args.sections.split(",") if s.strip()]
    sections = parse_sections(raw)

    people_map = {}
    if args.people_map and os.path.exists(args.people_map):
        with open(args.people_map, "r", encoding="utf-8") as pf:
            people_map = json.load(pf)

    md = build_markdown(title, sow, ordered_sections, sections, people_map)
    with open(args.outfile, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Wrote: {args.outfile}")

if __name__ == "__main__":
    main()
