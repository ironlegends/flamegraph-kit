"""Render one folded stack metric as a static SVG flame graph."""

import argparse
import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path


@dataclass
class Frame:
    total: int = 0
    own: int = 0
    children: dict = field(default_factory=dict)


def parse(source):
    if not source.is_file():
        raise ValueError
    with source.open("rb") as stream:
        raw = stream.read(8_388_609)
    if len(raw) > 8_388_608:
        raise ValueError
    root = Frame()
    nodes = depth = 0
    for line in raw.decode("utf-8-sig").split("\n"):
        if not line.strip():
            continue
        stack, weight = line.rsplit(None, 1)
        if not re.fullmatch(r"[0-9]{1,18}", weight) or not int(weight):
            raise ValueError
        amount = int(weight)
        if stack.count(";") >= 128:
            raise ValueError
        frames = stack.split(";")
        depth = max(depth, len(frames))
        current = root
        current.total += amount
        for name in frames:
            if not name.strip() or len(name) > 512 or not name.isprintable():
                raise ValueError
            if name not in current.children:
                nodes += 1
                if nodes > 50000:
                    raise ValueError
                current.children[name] = Frame()
            current = current.children[name]
            current.total += amount
        current.own += amount
    if not root.total:
        raise ValueError
    return root, depth


def render(root, depth, unit):
    height = 138 + depth * 34
    title = f"Flame graph · {root.total:,} {unit}"
    parts = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}"
 width="1200" height="{height}" role="img" aria-labelledby="title">
<title id="title">{title}</title>
<defs>"""
    ]
    for i, (top, bottom) in enumerate(
        [
            ("#ffe29a", "#ffc456"),
            ("#ffcb78", "#ffa449"),
            ("#ffa95d", "#ff8948"),
            ("#ff9468", "#f77241"),
        ]
    ):
        parts.append(
            f'<linearGradient id="c{i}" x2="0" y2="1">'
            f'<stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/>'
            "</linearGradient>"
        )
    parts.append(f"""</defs>
<style>text{{font-family:system-ui,sans-serif;fill:#2c1a11}}g text{{font:14px monospace;pointer-events:none}}g:hover rect{{fill:#fff0bc}}</style>
<rect width="1200" height="{height}" fill="#fffcf6"/>
<text x="28" y="44" font-size="28" font-weight="700">Flame graph</text>
<text x="1172" y="44" font-size="22" text-anchor="end">{root.total:,} {unit}</text>
<text x="28" y="73" font-size="15">Width shows inclusive weight. Read from the bottom up.</text>
<path d="M28 91H1172" stroke="#e6d8c2"/>""")

    aliases = {}

    def draw(parent, offset, level):
        y = height - 30 - level * 34
        for name, child in sorted(parent.children.items()):
            if "/" in name or "\\" in name:
                name = aliases.setdefault(name, f"[path {len(aliases) + 1}]")
            x = 28 + 1144 * offset / root.total
            width = 1144 * child.total / root.total
            share = child.total / root.total
            color = (level + sum(map(ord, name))) % 4
            detail = f"{escape(name)} · {child.total:,} {unit} ({share:.2%}) · self {child.own:,} {unit}"
            parts.append(
                f'<g><title>{detail}</title><rect x="{x}" y="{y}" width="{width}" '
                f'height="33" rx="3" fill="url(#c{color})" stroke="#fffcf6" stroke-width=".65"/>'
            )
            if width >= 48:
                limit = int((width - 16) / (9 if name.isascii() else 16))
                label = name if len(name) <= limit else name[: limit - 1] + "…"
                parts.append(f'<text x="{x + 8}" y="{y + 22}">{escape(label)}</text>')
            parts.append("</g>")
            draw(child, offset, level + 1)
            offset += child.total

    draw(root, 0, 1)
    return "\n".join(parts + ["</svg>"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--unit", default="samples")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 _-]{0,31}", args.unit):
        parser.error("use a short plain unit label")
    try:
        svg = render(*parse(args.source), args.unit)
    except (ValueError, OSError):
        parser.error(
            "expected readable UTF-8 folded stacks with positive integer weights within limits"
        )
    try:
        with args.out.open("x", encoding="utf-8") as output:
            output.write(svg)
    except OSError:
        parser.error("choose a new writable SVG path")


if __name__ == "__main__":
    main()
