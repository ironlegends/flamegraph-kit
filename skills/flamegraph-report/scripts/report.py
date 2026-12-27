"""Build an offline HTML report from one or more paired comparison summaries."""

import argparse
import json
import math
from html import escape
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def validate(data):
    """Check the comparator contract before rendering any scenario."""
    require(isinstance(data, dict), "Expected a summary object")
    a, b = data["before"], data["after"]
    for side in (a, b):
        require(isinstance(side, dict), "Invalid context")
        for key in (
            "scenario",
            "metric",
            "unit",
            "mode",
            "platform",
            "revision",
            "better",
        ):
            require(isinstance(side[key], str) and side[key].strip(), f"Invalid {key}")
    require(a["better"] in ("lower", "higher"), "Invalid direction")
    require(dict(a, revision=None) == dict(b, revision=None), "Incompatible contexts")
    n, ab, count = data["pairs"], data["order_AB"], data["samples_per_side"]
    require(
        all(type(x) is int for x in (n, ab, count)) and count >= n > 0 and 0 <= ab <= n,
        "Invalid sample counts",
    )
    require(
        isinstance(data["warnings"], list)
        and all(isinstance(w, str) for w in data["warnings"]),
        "Invalid warnings",
    )
    direction = 1 if a["better"] == "higher" else -1
    if "peak_bytes" in data:
        peaks = data["peak_bytes"]
        require(
            isinstance(peaks, dict)
            and all(type(peaks.get(k)) is int and peaks[k] >= 0 for k in ("A", "B")),
            "Invalid peak bytes",
        )
    for key in ("p50", "p95"):
        row = data[key]
        if key == "p95" and (count < 100 or n < 8):
            require(row is None, "Insufficient observations for p95")
            continue
        require(isinstance(row, dict), f"Expected {key} summary")
        before, after, delta, pct = (
            row[k] for k in ("before", "after", "delta", "improvement_pct")
        )
        require(
            all(map(finite, (before, after, delta, pct))) and min(before, after) > 0,
            f"Invalid {key} values",
        )
        require(
            delta == after - before
            and math.isclose(pct, direction * (delta / before) * 100),
            f"Inconsistent {key} change",
        )
        ci = row["delta_ci95"]
        if n < 8:
            require(ci is None, "Too few blocks for an interval")
        else:
            require(
                isinstance(ci, list)
                and len(ci) == 2
                and all(map(finite, ci))
                and ci[0] <= ci[1],
                f"Invalid {key} interval",
            )


def number(value):
    if value == 0:
        return "0"
    if 0.001 <= abs(value) < 1e12:
        return f"{value:,.6f}".rstrip("0").rstrip(".")
    return f"{value:.5g}"


def gain(row):
    if row is None:
        return "Withheld"
    pct = row["improvement_pct"]
    sign = "+" if pct > 0 else "-" if pct < 0 else ""
    amount = (
        f"{abs(pct):.2f}".rstrip("0").rstrip(".")
        if 0.01 <= abs(pct) < 1e6
        else number(abs(pct))
    )
    return sign + amount + "%"


def chart(key, row, unit):
    name = "Median" if key == "p50" else "95th percentile"
    title = f"<h3>{name} <small>{key}</small></h3>"
    if row is None:
        return f"<section>{title}<strong>Withheld</strong><p>Requires at least 8 paired blocks and 100 samples per side.</p></section>"
    peak = max(row["before"], row["after"])
    bars = "".join(
        f'<div class="bar"><span>{side.title()}</span><b>{number(row[side])} {unit}</b>'
        f'<div aria-hidden="true"><i style="width:{100 * (row[side] / peak):.6f}%"></i></div></div>'
        for side in ("before", "after")
    )
    ci = row["delta_ci95"]
    interval = (
        "Descriptive only"
        if ci is None
        else f"{number(ci[0])} to {number(ci[1])} {unit}"
    )
    if ci and ci[0] <= 0 <= ci[1]:
        interval += " · Direction uncertain"
    return f"""<section>{title}<strong>{gain(row)}</strong> <small>gain</small>{bars}
    <dl><dt>After − before</dt><dd>{number(row["delta"])} {unit}</dd>
    <dt>95% delta interval</dt><dd>{interval}</dd></dl></section>"""


def panel(data, i):
    a = {
        key: escape(value)
        for key, value in data["before"].items()
        if isinstance(value, str)
    }
    warnings = "".join(f"<li>{escape(w)}</li>" for w in data["warnings"])
    notes = (
        f"<aside><h3>Measurement limits</h3><ul>{warnings}</ul></aside>"
        if warnings
        else ""
    )
    ab = data["order_AB"]
    peaks = data.get("peak_bytes")
    memory = (
        f"<p>Peak bytes · Before <b>{peaks['A']:,}</b> → After <b>{peaks['B']:,}</b></p>"
        if peaks
        else ""
    )
    return f"""<article data-name="{i:02} · {a["scenario"]}" id="panel{i}" aria-labelledby="scenario{i}">
    <div class="context"><div><h2>{a["metric"]} <small>({a["unit"]})</small></h2>
    <p>{a["better"].capitalize()} is better · {a["mode"]} · {a["platform"]}</p></div>
    <p>Before <b>{a["revision"]}</b> → After <b>{escape(data["after"]["revision"])}</b></p></div>
    <div class="charts">{chart("p50", data["p50"], a["unit"])}{chart("p95", data["p95"], a["unit"])}</div>
    <p class="counts"><span><b>{data["pairs"]}</b> paired blocks</span>
    <span><b>{data["samples_per_side"]}</b> samples per side</span>
    <span>Run order <b>{ab}</b> AB · <b>{data["pairs"] - ab}</b> BA</span></p>
    {memory}{notes}</article>"""


def overview(row):
    if row is None:
        return "Withheld"
    ci = row["delta_ci95"]
    if ci is None:
        label = "Descriptive"
    elif ci[0] <= 0 <= ci[1]:
        label = "Uncertain"
    elif row["improvement_pct"] < 0:
        label = "Loss"
    elif row["improvement_pct"] > 0:
        label = "Gain"
    else:
        label = "Unchanged"
    return f"{gain(row)}<small>{label}</small>"


def render(inputs):
    controls, panels, rules, rows = [], [], [], []
    for i, data in enumerate(inputs, 1):
        scenario = escape(data["before"]["scenario"])
        checked = " checked" if i == 1 else ""
        controls.append(
            f'<input type="radio" name="scenario" id="s{i}" aria-controls="panel{i}"{checked}><label id="scenario{i}" for="s{i}"><b>{i:02}</b> {scenario}</label>'
        )
        rules.append(f"#s{i}:checked ~ #panel{i} {{display:block}}")
        panels.append(panel(data, i))
        rows.append(
            f'<tr><th scope="row">{i:02} · {scenario}<small>{escape(data["before"]["metric"])} ({escape(data["before"]["unit"])})</small></th><td>{overview(data["p50"])}</td><td>{overview(data["p95"])}</td></tr>'
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Performance comparison · Flamegraph Kit</title>
<style>{CSS}
{"".join(rules)}</style></head><body><main>
<header><span class="mark" aria-hidden="true"></span>Flamegraph Kit <small>Paired measurements</small></header>
<h1>Performance comparison</h1>
<p>Positive gains favor the candidate. Negative gains favor the baseline.</p>
<fieldset><legend>Scenario</legend>{"".join(controls)}{"".join(panels)}</fieldset>
<div class="ledger"><table><caption>Gains across scenarios</caption>
<thead><tr><th scope="col">Scenario</th><th scope="col">p50</th><th scope="col">p95</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<footer><section><h3>What does the gain cost?</h3>
<p>Check for losses in other scenarios and the tail. Compare memory, setup work and maintenance against your budget. Verify correctness before deciding.</p></section>
<section><h3>Reading the intervals</h3><p>Bars start at zero and scale separately for each percentile. Intervals use paired block resampling. An interval covering zero leaves the direction uncertain. Results apply only to the workloads shown.</p></section></footer>
</main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summaries", nargs="+", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    inputs = []
    for path in args.summaries:
        try:
            require(
                not args.out.exists() or not args.out.samefile(path),
                "Output would overwrite an input",
            )
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            validate(data)
            inputs.append(data)
        except (KeyError, ValueError, OSError, OverflowError, RecursionError) as exc:
            parser.error(f"{path}: invalid comparison summary ({exc})")
    try:
        page = render(inputs).encode("utf-8")
        with args.out.open("xb") as output:
            output.write(page)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


CSS = """
:root{--ink:#272620;--paper:#faf7ee;--muted:#645f53;--line:#d8d2c2;--ember:#ef622c;--mono:Consolas,"Liberation Mono",monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
main{width:min(1100px,92%);margin:auto;padding-bottom:3rem}
header,.context,.counts{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
header{padding:1.4rem 0;border-bottom:1px solid var(--ink);font-size:1.17rem;font-weight:750;letter-spacing:-.04em}
.mark{width:32px;height:24px;background:var(--ember);clip-path:polygon(0 100%,0 75%,100% 75%,100% 100%,0 100%,0 60%,15% 60%,15% 35%,80% 35%,80% 60%,0 60%,0 23%,38% 23%,38% 0,63% 0,63% 23%,0 23%)}
small,legend,thead{font:600 .77rem/1.5 var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
header small{margin-left:auto}
h1{font:normal clamp(2.3rem,5.8vw,4.5rem)/1.05 Georgia,serif;letter-spacing:-.05em;margin:.55em 0 .17em}
h2,h3,p,dl{margin:0}
h2{font-size:1.45rem;letter-spacing:-.03em}
h2::first-letter{ text-transform:uppercase}
h3{font-size:1.05rem;letter-spacing:-.015em}
h3 small{float:right}
p,dt,.bar span{color:var(--muted)}
b,strong,dd,td{font-family:var(--mono);font-variant-numeric:tabular-nums}
fieldset{border:none;padding:0;min-width:0;margin:2rem 0 1.5rem}
legend{padding:0 0 .6rem}
input{position:absolute;width:1px;height:1px;clip-path:inset(50%)}
label{display:inline-block;max-width:100%;padding:.7rem 1rem;border:1px solid var(--line);border-radius:6px;margin:0 .5rem .5rem 0;cursor:pointer;font-weight:600}
label b{margin-right:.6rem;font-size:.85rem}
label:hover{border-color:var(--ink)}
input:focus-visible+label{outline:3px solid #a53a0b;outline-offset:3px}
input:checked+label{color:white;background:var(--ink);border-color:var(--ink)}
input:checked+label b{color:#ff9468}
article{display:none}
.context,.counts{justify-content:space-between;font-size:.9rem}
.context{padding:.65rem 0 1rem}
.charts,footer{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.1rem}
.charts section{background:#fffef9;padding:clamp(1rem,2vw,1.6rem);border:1px solid var(--line);border-radius:12px}
strong{display:inline-block;font-size:clamp(2rem,4vw,3.3rem);letter-spacing:-.065em;line-height:1.3;margin:.14em 0 .25em}
.bar,dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:.35rem .5rem;font-size:.92rem}
.bar{margin-bottom:.85rem}
.bar div{grid-column:1/-1;background:#efede5;border-radius:2px}
.bar i{display:block;background:var(--ink);height:.85rem;border-radius:2px}
.bar+.bar i{background:var(--ember)}
.bar b,dd,td{text-align:right;margin:0}
dl{border-top:1px solid var(--line);margin-top:1.3rem;padding-top:1rem}
.counts{padding:1rem 0;gap:.6rem}
aside{background:#ffecd8;border-left:4px solid var(--ember);padding:1rem}
ul{margin:.3rem 0;padding-left:1.3rem}
.ledger{color:var(--paper);background:var(--ink);border-radius:12px;padding:1.4rem clamp(.8rem,2vw,1.6rem)}
table{border-collapse:collapse;width:100%;table-layout:fixed}
caption{text-align:left;font:1.7rem Georgia,serif;letter-spacing:-.02em;margin-bottom:.7rem}
th{text-align:left;font-weight:550;width:52%}
th,td{padding:.65rem 0}
thead th:not(:first-child){width:24%;text-align:right}
tbody tr{border-top:1px solid #57544b}
tbody tr:last-child>*{padding-bottom:0}
thead,tbody small{color:#d4cebf}
tbody small{display:block;font-weight:400;letter-spacing:0;text-transform:none}
td{font-size:1.2rem}
footer{padding:1.6rem 0;font-size:.95rem}
footer p{margin-top:.4rem}
@media(max-width:760px){
  .charts,footer{grid-template-columns:minmax(0,1fr)}
  .context,header{gap:.4rem}
  header small{font-size:.65rem}
  table,td{font-size:.84rem} tbody small{font-size:.69rem}
  label{display:block;margin-right:0}
  dl{grid-template-columns:minmax(0,1fr) minmax(0,1.25fr)}
}
@media print{
  body{background:white;font-size:11pt}
  main{width:100%}
  input,legend,label{display:none}
  article{display:block;break-inside:avoid}
  article::before{content:attr(data-name);font-weight:bold}
  .ledger,thead,tbody small{background:white;color:black}
  .bar i{print-color-adjust:exact}
  .charts{grid-template-columns:repeat(2,minmax(0,1fr))}
}
"""


if __name__ == "__main__":
    main()
