#!/usr/bin/env python3
"""Generate a zero-dependency local review.html deck for talk-cleanup."""

import html
import json
import os
import sys
from pathlib import Path


def parse_ts(ts: str) -> float:
    parts = ts.strip().split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def load_cuts(tsv_path: Path) -> list[dict]:
    rows = []
    if not tsv_path.exists():
        return rows
    lines = tsv_path.read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        if not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) < 3:
            continue
        start, end, action = cols[0].strip(), cols[1].strip(), cols[2].strip()
        notes = cols[3].strip() if len(cols) > 3 else ""
        rows.append({
            "start": start,
            "end": end,
            "start_sec": round(parse_ts(start), 3),
            "end_sec": round(parse_ts(end), 3),
            "action": action if action in ("keep", "cut") else "keep",
            "notes": notes,
        })
    return rows


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: build-review-deck.py <workdir> [source-video]", file=sys.stderr)
        return 1

    workdir = Path(sys.argv[1]).resolve()
    source_arg = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    cuts = load_cuts(workdir / "cuts.tsv")

    sample_exists = (workdir / "sample.mp4").exists()
    clean_wav = "clean_48k.wav" if (workdir / "clean_48k.wav").exists() else ""
    raw_wav = "raw_48k.wav" if (workdir / "raw_48k.wav").exists() else ""
    source_rel = ""
    if source_arg and source_arg.exists():
        source_rel = os.path.relpath(source_arg, workdir).replace(os.sep, "/")

    title = workdir.name.removesuffix("-work")
    cuts_json = json.dumps(cuts, ensure_ascii=True)

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Talk Cleanup Review: {html.escape(title)}</title>
<style>
:root {{
  --bg-light: #f7f8fa;
  --bg-dark: #14161b;
  --surface-light: #ffffff;
  --surface-dark: #1d2028;
  --border-light: #d7dce3;
  --border-dark: #313643;
  --text-light: #181c24;
  --text-dark: #eef1f6;
  --muted-light: #5c6473;
  --muted-dark: #9aa3b5;
  --accent-light: #4f46e5;
  --accent-dark: #818cf8;
  --keep-light: #e7f6ec;
  --keep-dark: #163022;
  --cut-light: #fceaea;
  --cut-dark: #351a1d;

  --bg: var(--bg-light);
  --surface: var(--surface-light);
  --border: var(--border-light);
  --text: var(--text-light);
  --muted: var(--muted-light);
  --accent: var(--accent-light);
  --keep-bg: var(--keep-light);
  --cut-bg: var(--cut-light);

  color-scheme: light dark;
  accent-color: var(--accent);
}}
@media (prefers-color-scheme: dark) {{
  :root {{
    --bg: var(--bg-dark);
    --surface: var(--surface-dark);
    --border: var(--border-dark);
    --text: var(--text-dark);
    --muted: var(--muted-dark);
    --accent: var(--accent-dark);
    --keep-bg: var(--keep-dark);
    --cut-bg: var(--cut-dark);
  }}
}}
@supports (color: light-dark(white, black)) {{
  :root {{
    --bg: light-dark(var(--bg-light), var(--bg-dark));
    --surface: light-dark(var(--surface-light), var(--surface-dark));
    --border: light-dark(var(--border-light), var(--border-dark));
    --text: light-dark(var(--text-light), var(--text-dark));
    --muted: light-dark(var(--muted-light), var(--muted-dark));
    --accent: light-dark(var(--accent-light), var(--accent-dark));
    --keep-bg: light-dark(var(--keep-light), var(--keep-dark));
    --cut-bg: light-dark(var(--cut-light), var(--cut-dark));
  }}
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 1.25rem;
  font: 15px/1.5 system-ui, -apple-system, sans-serif;
  background: var(--bg);
  color: var(--text);
}}
main {{ max-inline-size: 1120px; margin-inline: auto; display: grid; gap: 1.25rem; }}
header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0.75rem; }}
h1 {{ margin: 0; font-size: 1.35rem; }}
.stats {{ color: var(--muted); font-variant-numeric: tabular-nums; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1rem; }}
.card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1rem;
  display: grid;
  gap: 0.75rem;
}}
.card h2 {{ margin: 0; font-size: 1rem; }}
video, audio {{ width: 100%; border-radius: 6px; }}
.ab-row {{ display: grid; gap: 0.5rem; }}
.ab-label {{ font-size: 0.85rem; color: var(--muted); font-weight: 600; }}
.toolbar {{ display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }}
button {{
  font: inherit;
  padding: 0.45rem 0.85rem;
  border-radius: 6px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  cursor: pointer;
}}
button.primary {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
button.ts {{ font-family: ui-monospace, monospace; font-size: 0.85rem; padding: 0.2rem 0.45rem; }}
.table-wrapper {{
  overflow: auto;
  max-inline-size: 100%;
  max-block-size: min(520px, 65vh);
  container-type: inline-size;
  border: 1px solid var(--border);
  border-radius: 8px;
}}
table {{ width: 100%; border-collapse: separate; border-spacing: 0; }}
caption {{ text-align: left; padding: 0.65rem 0.75rem; font-weight: 600; color: var(--muted); }}
thead th {{
  position: sticky;
  inset-block-start: 0;
  z-index: 1;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  text-align: left;
  padding: 0.55rem 0.75rem;
  font-size: 0.85rem;
}}
tbody td, tbody th {{
  padding: 0.5rem 0.75rem;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
}}
tr.keep {{ background: var(--keep-bg); }}
tr.cut {{ background: var(--cut-bg); opacity: 0.82; }}
input.notes {{
  width: 100%;
  font: inherit;
  padding: 0.25rem 0.45rem;
  border: 1px solid var(--border);
  border-radius: 4px;
  background: var(--surface);
  color: var(--text);
}}
@container (width < 600px) {{
  table, thead, tbody, tr, th, td {{ display: block; }}
  thead {{ display: none; }}
  tr {{ margin-block-end: 0.75rem; border: 1px solid var(--border); border-radius: 6px; }}
  td::before {{ font-weight: 600; color: var(--muted); margin-inline-end: 0.4rem; }}
  td:nth-child(2)::before {{ content: "Start:"; }}
  td:nth-child(3)::before {{ content: "End:"; }}
  td:nth-child(4)::before {{ content: "Notes:"; }}
}}
</style>
</head>
<body>
<main>
  <header>
    <h1>Talk Cleanup Review: {html.escape(title)}</h1>
    <div id="stats" class="stats"></div>
  </header>

  <section class="grid">
    <div class="card">
      <h2>Edited Preview (sample.mp4)</h2>
      {"<video controls preload='metadata' src='sample.mp4'></video>" if sample_exists else "<p>No sample.mp4 rendered yet.</p>"}
    </div>
    <div class="card">
      <h2>Audio A/B (Click Any Timestamp Below to Seek)</h2>
      <div class="ab-row">
        <span class="ab-label">Cleaned (DeepFilterNet3 + loudnorm)</span>
        {"<audio id='cleanAudio' controls preload='metadata' src='" + clean_wav + "'></audio>" if clean_wav else "<p>No clean_48k.wav found.</p>"}
      </div>
      <div class="ab-row">
        <span class="ab-label">Raw Extracted Audio</span>
        {"<audio id='rawAudio' controls preload='metadata' src='" + raw_wav + "'></audio>" if raw_wav else "<p>No raw_48k.wav found.</p>"}
      </div>
      {"<div class='ab-row'><span class='ab-label'>Original Source Video</span><video id='srcVideo' controls preload='metadata' src='" + html.escape(source_rel) + "'></video></div>" if source_rel else ""}
    </div>
  </section>

  <section class="card">
    <div class="toolbar">
      <button class="primary" id="downloadBtn">Download cuts.tsv</button>
      <button id="copyBtn">Copy cuts.tsv</button>
      <span id="copyStatus" class="stats" aria-live="polite"></span>
    </div>
    <div tabindex="0" role="region" aria-labelledby="cuts-caption" class="table-wrapper">
      <table>
        <caption id="cuts-caption">Interactive Cut List (check to keep, uncheck to cut)</caption>
        <thead>
          <tr>
            <th>Keep</th>
            <th>Start</th>
            <th>End</th>
            <th>Notes</th>
          </tr>
        </thead>
        <tbody id="cutsBody"></tbody>
      </table>
    </div>
  </section>
</main>
<script>
const rows = {cuts_json};
const tbody = document.getElementById("cutsBody");
const statsEl = document.getElementById("stats");
const cleanAudio = document.getElementById("cleanAudio");
const rawAudio = document.getElementById("rawAudio");
const srcVideo = document.getElementById("srcVideo");

function seekAll(sec) {{
  for (const el of [cleanAudio, rawAudio, srcVideo]) {{
    if (el) {{ el.currentTime = sec; }}
  }}
  if (cleanAudio) {{ cleanAudio.play().catch(() => {{}}); }}
}}

function fmtSec(s) {{
  const m = Math.floor(s / 60);
  const rem = (s % 60).toFixed(1).padStart(4, "0");
  return `${{m}}m ${{rem}}s`;
}}

function updateStats() {{
  let keep = 0, cut = 0;
  for (const r of rows) {{
    const dur = Math.max(0, r.end_sec - r.start_sec);
    if (r.action === "keep") keep += dur;
    else cut += dur;
  }}
  statsEl.textContent = `Kept: ${{fmtSec(keep)}} | Cut: ${{fmtSec(cut)}} | Total: ${{fmtSec(keep + cut)}}`;
}}

function render() {{
  tbody.innerHTML = "";
  rows.forEach((r, idx) => {{
    const tr = document.createElement("tr");
    tr.className = r.action;

    const th = document.createElement("th");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = r.action === "keep";
    cb.setAttribute("aria-label", `Keep segment ${{idx + 1}}`);
    cb.addEventListener("change", () => {{
      r.action = cb.checked ? "keep" : "cut";
      tr.className = r.action;
      updateStats();
    }});
    th.appendChild(cb);

    const tdStart = document.createElement("td");
    const btnS = document.createElement("button");
    btnS.type = "button";
    btnS.className = "ts";
    btnS.textContent = r.start;
    btnS.addEventListener("click", () => seekAll(r.start_sec));
    tdStart.appendChild(btnS);

    const tdEnd = document.createElement("td");
    const btnE = document.createElement("button");
    btnE.type = "button";
    btnE.className = "ts";
    btnE.textContent = r.end;
    btnE.addEventListener("click", () => seekAll(Math.max(0, r.end_sec - 1.5)));
    tdEnd.appendChild(btnE);

    const tdNotes = document.createElement("td");
    const inp = document.createElement("input");
    inp.type = "text";
    inp.className = "notes";
    inp.value = r.notes;
    inp.addEventListener("input", () => {{ r.notes = inp.value; }});
    tdNotes.appendChild(inp);

    tr.append(th, tdStart, tdEnd, tdNotes);
    tbody.appendChild(tr);
  }});
  updateStats();
}}

function toTSV() {{
  const lines = ["start\\tend\\taction\\tnotes"];
  for (const r of rows) {{
    lines.push([r.start, r.end, r.action, r.notes.replace(/\\t/g, " ")].join("\\t"));
  }}
  return lines.join("\\n") + "\\n";
}}

document.getElementById("downloadBtn").addEventListener("click", () => {{
  const blob = new Blob([toTSV()], {{ type: "text/tab-separated-values" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "cuts.tsv";
  a.click();
  URL.revokeObjectURL(a.href);
}});

document.getElementById("copyBtn").addEventListener("click", async () => {{
  await navigator.clipboard.writeText(toTSV());
  const st = document.getElementById("copyStatus");
  st.textContent = "Copied cuts.tsv to clipboard";
  setTimeout(() => {{ st.textContent = ""; }}, 2500);
}});

render();
</script>
</body>
</html>
"""
    out = workdir / "review.html"
    out.write_text(page, encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
