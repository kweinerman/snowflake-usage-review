#!/usr/bin/env python3
"""Build one self-contained HTML usage report from query result JSON files.

Expects files in --data named after the shared SQL templates, each a JSON array of row objects
with lowercase keys: top_warehouses, monthly_by_warehouse, warehouse_heatmap, warehouse_load,
workload_patterns, services_monthly. Missing files produce empty sections.

Chart.js is embedded from skill/assets/chart.umd.js so the file opens with no network access.
"""

import argparse
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHART_JS = HERE.parent / "assets" / "chart.umd.js"
NAMES = [
    "top_warehouses",
    "monthly_by_warehouse",
    "warehouse_heatmap",
    "warehouse_load",
    "workload_patterns",
    "services_monthly",
]

JS = r"""
const D = __DATA__;
const PAL = ['#11567f','#29b5e8','#ff9f36','#7d44cf','#d45b90','#2ca58d','#4c78a8','#8c6d31','#e45756','#6b7280','#b8c0cc'];
const grid = 'rgba(100,100,100,0.2)';

const months = [...new Set(D.monthly.map(r => r.month))].sort();
const whs = [...new Set(D.monthly.map(r => r.warehouse_name))];
new Chart(document.getElementById('monthChart'), {
  type: 'bar',
  data: { labels: months, datasets: whs.map((w, i) => ({
    label: w, backgroundColor: PAL[i % PAL.length],
    data: months.map(m => D.monthly.filter(r => r.month === m && r.warehouse_name === w).reduce((s, r) => s + r.credits, 0))
  })) },
  options: { responsive: true, maintainAspectRatio: false,
    scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, grid: { color: grid }, title: { display: true, text: 'Credits' } } },
    plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 10 } } } } }
});

const DAYS = ['', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const tabs = document.getElementById('whTabs');
let loadChart = null;
function shade(v, mx) {
  if (!v) return 'background:#fff;color:#c4c9d1';
  const k = Math.min(1, v / mx);
  return 'background:rgb(' + Math.round(240 + (17 - 240) * k) + ',' + Math.round(249 + (86 - 249) * k) + ',' + Math.round(255 + (127 - 255) * k) + ');color:' + (k > 0.55 ? '#fff' : '#1f2937');
}
function show(name) {
  const rows = D.heatmap.filter(r => r.warehouse_name === name);
  const cells = {};
  let mx = 0;
  rows.forEach(r => { const v = r.days ? r.credits / r.days : 0; cells[r.dow + '-' + r.hr] = v; if (v > mx) mx = v; });
  let t = '<thead><tr><th></th>';
  for (let h = 0; h < 24; h++) t += '<th>' + h + '</th>';
  t += '</tr></thead><tbody>';
  for (let d = 1; d <= 7; d++) {
    t += '<tr><th>' + DAYS[d] + '</th>';
    for (let h = 0; h < 24; h++) { const v = cells[d + '-' + h] || 0; t += '<td style="' + shade(v, mx) + ';padding:3px 2px;text-align:center;font-size:.7rem" title="' + v.toFixed(2) + ' avg credits">' + (v ? v.toFixed(1) : '') + '</td>'; }
    t += '</tr>';
  }
  document.getElementById('heatTable').innerHTML = t + '</tbody>';

  const L = D.load.filter(r => r.warehouse_name === name);
  const hrs = [...Array(24).keys()];
  const byHr = h => L.find(r => r.hr === h) || {statements: 0, pct_queued_over_1s: 0};
  if (loadChart) loadChart.destroy();
  loadChart = new Chart(document.getElementById('loadChart'), {
    data: { labels: hrs, datasets: [
      { type: 'bar', label: 'Statements', data: hrs.map(h => byHr(h).statements), backgroundColor: '#29b5e8', yAxisID: 'y' },
      { type: 'line', label: '% waited over 1 second', data: hrs.map(h => byHr(h).pct_queued_over_1s), borderColor: '#ff9f36', backgroundColor: '#ff9f36', yAxisID: 'y1', tension: 0.25 } ] },
    options: { responsive: true, maintainAspectRatio: false,
      scales: { x: { grid: { display: false }, title: { display: true, text: 'Hour of day (ET)' } },
        y: { grid: { color: grid }, title: { display: true, text: 'Statements' } },
        y1: { position: 'right', min: 0, max: 100, grid: { display: false }, title: { display: true, text: '% waited' } } },
      plugins: { legend: { position: 'bottom' } } }
  });
  Array.prototype.forEach.call(tabs.children, b => { b.className = b.dataset.n === name ? 'on' : ''; });
}
whs.forEach(n => {
  const b = document.createElement('button');
  b.textContent = n; b.dataset.n = n;
  b.addEventListener('click', () => show(n));
  tabs.appendChild(b);
});
if (whs.length) show(whs[0]);
"""

CSS = """
body { font-family: -apple-system, system-ui, 'Segoe UI', sans-serif; max-width: 1100px; margin: 0 auto; padding: clamp(16px,4vw,32px); color: #1f2937; line-height: 1.5; }
h1 { color: #0b3a5a; margin: 0 0 4px; } h2 { color: #0b3a5a; border-bottom: 2px solid #29b5e8; padding-bottom: 4px; margin-top: 36px; }
.sub, .note { color: #6b7280; font-size: .85rem; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px,1fr)); gap: 12px; margin: 16px 0; }
.kpi { border: 1px solid #d1d5db; border-left: 4px solid #29b5e8; border-radius: 6px; padding: 10px 14px; }
.kpi .v { font-size: 1.5rem; font-weight: 700; color: #0b3a5a; } .kpi .l { font-size: .8rem; color: #6b7280; }
.chart { position: relative; width: 100%; height: 340px; } .chart > canvas { width: 100% !important; height: 100% !important; }
.wrap { overflow-x: auto; margin: 8px 0 16px; }
table { border-collapse: collapse; width: 100%; font-size: .84rem; }
th, td { border: 1px solid #d1d5db; padding: 5px 8px; text-align: left; vertical-align: top; }
th { background: #11567f; color: #fff; font-weight: 600; } td.n { text-align: right; font-variant-numeric: tabular-nums; }
.tabs { display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }
.tabs button { font: inherit; font-size: .85rem; padding: 5px 11px; border: 1px solid #11567f; background: #fff; color: #11567f; border-radius: 16px; cursor: pointer; }
.tabs button.on { background: #11567f; color: #fff; }
.facts li { margin: 6px 0; } .review { border-left: 4px solid #ff9f36; background: #fff7ed; padding: 10px 14px; border-radius: 4px; }
"""


def esc(s):
    return html.escape(str(s))


def read_rows(data_dir, name):
    path = Path(data_dir) / f"{name}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text())


def facts(d):
    out = []
    monthly = d["monthly_by_warehouse"]
    total = sum(r["credits"] for r in monthly)
    if total:
        totals = {}
        for r in monthly:
            totals[r["month"]] = totals.get(r["month"], 0) + r["credits"]
        months = sorted(totals)
        out.append(f"Compute credits in the window: {total:,.0f}.")
        if len(months) > 1:
            deltas = [(months[i], totals[months[i]] - totals[months[i - 1]]) for i in range(1, len(months))]
            m, dv = max(deltas, key=lambda x: abs(x[1]))
            out.append(f"Largest month-over-month change: {dv:+,.0f} credits in {m}.")
    top = d["top_warehouses"]
    if top:
        s = sum(r["credits"] for r in top)
        out.append(f"Largest warehouse: {top[0]['warehouse_name']} at {top[0]['credits'] / s * 100:.0f}% of the top-{len(top)} total.")
    wl = d["workload_patterns"]
    if wl:
        by = {}
        for r in wl:
            by[r["workload"]] = by.get(r["workload"], 0) + r["credits"]
        tot = sum(by.values())
        best = sorted(by.items(), key=lambda x: -x[1])[:5]
        share = sum(v for _, v in best) / tot * 100 if tot else 0
        out.append(f"Top 5 workloads account for {share:.0f}% of attributed credits.")
    return out


def build(data_dir, title):
    d = {"monthly_by_warehouse": read_rows(data_dir, "monthly_by_warehouse")}
    for n in NAMES:
        d[n] = read_rows(data_dir, n)
    missing = [n for n in NAMES if not (Path(data_dir) / f"{n}.json").exists()]

    total = sum(r["credits"] for r in d["monthly_by_warehouse"])
    services_total = sum(r["credits"] for r in d["services_monthly"])

    wl = {}
    for r in d["workload_patterns"]:
        e = wl.setdefault(r["workload"], {"credits": 0, "statements": 0, "months": set()})
        e["credits"] += r["credits"]
        e["statements"] += r["statements"]
        e["months"].add(r["month"])
    wl_rows = sorted(wl.items(), key=lambda x: -x[1]["credits"])[:25]
    wl_html = "".join(
        f"<tr><td>{esc(k)}</td><td class='n'>{v['credits']:,.1f}</td><td class='n'>{v['statements']:,}</td><td class='n'>{len(v['months'])}</td></tr>"
        for k, v in wl_rows
    ) or "<tr><td colspan='4'>No workload data.</td></tr>"

    svc = {}
    for r in d["services_monthly"]:
        svc[r["service_type"]] = svc.get(r["service_type"], 0) + r["credits"]
    svc_html = "".join(
        f"<tr><td>{esc(k)}</td><td class='n'>{v:,.1f}</td></tr>" for k, v in sorted(svc.items(), key=lambda x: -x[1])
    ) or "<tr><td colspan='2'>No non-warehouse service credits.</td></tr>"

    fact_html = "".join(f"<li>{esc(f)}</li>" for f in facts(d))
    payload = {
        "monthly": d["monthly_by_warehouse"],
        "heatmap": d["warehouse_heatmap"],
        "load": d["warehouse_load"],
    }
    data_json = json.dumps(payload).replace("</", "<\\/")
    chart_js = CHART_JS.read_text()
    js = JS.replace("__DATA__", data_json)

    if missing:
        warn = "<p class='review'>Missing inputs, sections may be empty: " + esc(", ".join(missing)) + "</p>"
    else:
        warn = ""

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<meta name="snowflake-source" content="cortex-agent-authored"/>
<title>{esc(title)}</title>
<style>{CSS}</style></head>
<body>
<h1>{esc(title)}</h1>
<div class="sub">Generated from SNOWFLAKE.ACCOUNT_USAGE. Compute credits unless noted.</div>
{warn}
<div class="kpis">
  <div class="kpi"><div class="v">{total:,.0f}</div><div class="l">Warehouse compute credits in window</div></div>
  <div class="kpi"><div class="v">{services_total:,.0f}</div><div class="l">Non-warehouse service credits</div></div>
  <div class="kpi"><div class="v">{len(d['top_warehouses'])}</div><div class="l">Warehouses shown</div></div>
</div>

<h2>Facts from the data</h2>
<ul class="facts">{fact_html}</ul>
<div class="review">Review before sharing. The facts above are computed from the data. Any explanation you add about why usage changed is your interpretation and should be checked with the owning team.</div>

<h2>Monthly compute by warehouse</h2>
<div class="chart"><canvas id="monthChart"></canvas></div>

<h2>Warehouse heatmap and queueing</h2>
<div class="tabs" id="whTabs"></div>
<p class="note">Average credits per hour by weekday (1 = Mon) and hour (Eastern time), and statements per hour with the share that waited over 1 second for capacity.</p>
<div class="wrap"><table id="heatTable"></table></div>
<div class="chart"><canvas id="loadChart"></canvas></div>

<h2>Top workloads (attributed credits)</h2>
<p class="note">Attributed credits exclude idle warehouse time. Stored procedure and dbt credits sit on child statements.</p>
<div class="wrap"><table>
<thead><tr><th>Workload</th><th>Credits</th><th>Statements</th><th>Months active</th></tr></thead>
<tbody>{wl_html}</tbody></table></div>

<h2>Non-warehouse services</h2>
<div class="wrap"><table>
<thead><tr><th>Service type</th><th>Credits</th></tr></thead>
<tbody>{svc_html}</tbody></table></div>

<script>{chart_js}</script>
<script>{js}</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="directory with one JSON file per query")
    ap.add_argument("--out", required=True, help="output HTML path")
    ap.add_argument("--title", default="Snowflake usage review")
    args = ap.parse_args()
    Path(args.out).write_text(build(args.data, args.title))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
