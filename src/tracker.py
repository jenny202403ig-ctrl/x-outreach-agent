#!/usr/bin/env python3
"""
Outreach Tracker Generator

Reads candidate data from an Excel file, scores bios, detects noise,
and generates a self-contained HTML dashboard for tracking outreach.

Usage:
    python -m src.tracker --input candidates.xlsx --output tracker.html
"""

import argparse
import json
import html as html_mod
import sys

try:
    import openpyxl
except ImportError:
    print("Error: openpyxl is required. Install with: pip install openpyxl")
    sys.exit(1)

from .scorer import score_bio, extract_website, extract_email, compute_priority
from .noise import detect_noise


def process_row(row):
    """Process a single spreadsheet row into a candidate dict."""
    profile_url, email_col, name, username, followers, bio, \
        old_score, old_tier, old_A, old_B, old_C, old_D = row

    website = extract_website(bio)
    bio_email = extract_email(bio) or (email_col if email_col else None)
    result = score_bio(bio, username, website, display_name=name)
    is_noise, noise_reason = detect_noise(bio, name, username, followers or 0)
    old_score_int = int(old_score) if old_score is not None else 0
    score_changed = result['bio_score'] != old_score_int
    priority = compute_priority(result['bio_score'], followers or 0, bool(bio_email), is_noise)

    return {
        'profile_url': profile_url or '',
        'name': name or '',
        'userName': username or '',
        'followers': followers or 0,
        'bio': bio or '',
        'email': bio_email or '',
        'website': website or '',
        'old_score': old_score_int,
        'old_tier': old_tier or 'Discard',
        'score': result['bio_score'],
        'tier': result['tier'],
        'A': result['signal_A'],
        'B': result['signal_B'],
        'C': result['signal_C'],
        'D': result['signal_D'],
        'score_changed': score_changed,
        'is_noise': is_noise,
        'noise_reason': noise_reason or '',
        'priority': priority,
    }


def process_xlsx(xlsx_paths):
    """Read and process all xlsx files, returning deduplicated entries."""
    seen = set()
    entries = []

    for path in xlsx_paths:
        print(f"Reading {path}...")
        wb = openpyxl.load_workbook(path, read_only=True)
        ws = wb['bio_scores']
        count = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            username = row[3]
            if not username:
                continue
            key = username.lower()
            if key in seen:
                continue
            seen.add(key)
            entry = process_row(row)
            if entry['score'] == 0:
                continue
            entries.append(entry)
            count += 1
        wb.close()
        print(f"  Kept {count} entries")

    print(f"Total entries: {len(entries)}")
    return entries


def generate_html(entries, output_path):
    """Generate a self-contained HTML tracker dashboard."""
    data_json = json.dumps(entries, ensure_ascii=False)

    stats = {
        'total': len(entries),
        'qualified': sum(1 for e in entries if e['tier'] == 'Qualified'),
        'maybe': sum(1 for e in entries if e['tier'] == 'Maybe'),
        'noise': sum(1 for e in entries if e['is_noise']),
        'changed': sum(1 for e in entries if e['score_changed']),
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Outreach Tracker</title>
<style>
  :root {{
    --cream: #faf8f4;
    --ink: #1a1714;
    --stone: #7a7060;
    --moss: #4a7c2f;
    --border: #e8e4de;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, sans-serif; background: var(--cream); color: var(--ink); }}
  .header {{ background: rgba(26,23,20,0.95); color: white; padding: 16px 24px; }}
  .header h1 {{ font-size: 18px; font-weight: 500; }}
  .stats {{ display: flex; gap: 16px; padding: 20px 24px; flex-wrap: wrap; }}
  .stat {{ background: white; border: 1px solid var(--border); border-radius: 8px; padding: 16px; min-width: 120px; }}
  .stat-value {{ font-size: 28px; font-weight: 700; color: var(--moss); }}
  .stat-label {{ font-size: 12px; color: var(--stone); text-transform: uppercase; letter-spacing: 0.05em; }}
  .controls {{ padding: 12px 24px; display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  .controls input {{ padding: 8px 12px; border: 1px solid var(--border); border-radius: 6px; font-size: 14px; }}
  .controls button {{ padding: 8px 16px; border: 1px solid var(--border); border-radius: 6px; background: white; cursor: pointer; font-size: 13px; }}
  .controls button.active {{ background: var(--moss); color: white; border-color: var(--moss); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: var(--ink); color: white; padding: 10px 12px; text-align: left; cursor: pointer; white-space: nowrap; }}
  th:hover {{ background: #2a2720; }}
  td {{ padding: 8px 12px; border-bottom: 1px solid var(--border); }}
  tr:nth-child(even) {{ background: rgba(0,0,0,0.02); }}
  tr:hover {{ background: rgba(74,124,47,0.08); }}
  .tier-qualified {{ color: var(--moss); font-weight: 600; }}
  .tier-maybe {{ color: #b8860b; font-weight: 600; }}
  .noise {{ opacity: 0.5; }}
  .signal {{ display: inline-block; width: 18px; text-align: center; }}
  .signal-on {{ color: var(--moss); }}
  .signal-off {{ color: #ddd; }}
</style>
</head>
<body>

<div class="header"><h1>Outreach Tracker</h1></div>

<div class="stats">
  <div class="stat"><div class="stat-value">{stats['total']}</div><div class="stat-label">Total</div></div>
  <div class="stat"><div class="stat-value">{stats['qualified']}</div><div class="stat-label">Qualified</div></div>
  <div class="stat"><div class="stat-value">{stats['maybe']}</div><div class="stat-label">Maybe</div></div>
  <div class="stat"><div class="stat-value">{stats['noise']}</div><div class="stat-label">Noise</div></div>
  <div class="stat"><div class="stat-value">{stats['changed']}</div><div class="stat-label">Score Changed</div></div>
</div>

<div class="controls">
  <input type="text" id="search" placeholder="Search name/handle/bio..." style="width:250px">
  <button class="filter-btn active" data-tier="all">All</button>
  <button class="filter-btn" data-tier="Qualified">Qualified</button>
  <button class="filter-btn" data-tier="Maybe">Maybe</button>
  <button class="filter-btn" data-tier="Review">Review</button>
  <label style="margin-left:16px;font-size:13px"><input type="checkbox" id="hideNoise"> Hide noise</label>
  <button onclick="exportCSV()" style="margin-left:auto">Export CSV</button>
</div>

<div style="overflow-x:auto;padding:0 24px 40px">
<table id="tracker">
<thead><tr>
  <th data-col="priority">Pri</th>
  <th data-col="name">Name</th>
  <th data-col="userName">Handle</th>
  <th data-col="followers">Followers</th>
  <th data-col="score">Score</th>
  <th>A</th><th>B</th><th>C</th><th>D</th>
  <th data-col="tier">Tier</th>
  <th data-col="bio">Bio</th>
  <th>Noise</th>
</tr></thead>
<tbody id="tbody"></tbody>
</table>
</div>

<script>
const DATA = {data_json};
let sortCol = 'priority', sortDir = -1, filterTier = 'all', searchText = '', hideNoise = false;

function render() {{
  let rows = DATA.filter(r => {{
    if (filterTier !== 'all' && r.tier !== filterTier) return false;
    if (hideNoise && r.is_noise) return false;
    if (searchText) {{
      const s = searchText.toLowerCase();
      if (!(r.name.toLowerCase().includes(s) || r.userName.toLowerCase().includes(s) || r.bio.toLowerCase().includes(s))) return false;
    }}
    return true;
  }});
  rows.sort((a, b) => {{
    let va = a[sortCol], vb = b[sortCol];
    if (typeof va === 'string') return sortDir * va.localeCompare(vb);
    return sortDir * ((va || 0) - (vb || 0));
  }});
  const tbody = document.getElementById('tbody');
  tbody.innerHTML = rows.map(r => `
    <tr class="${{r.is_noise ? 'noise' : ''}}">
      <td>${{r.priority}}</td>
      <td><a href="${{r.profile_url}}" target="_blank">${{esc(r.name)}}</a></td>
      <td>@${{esc(r.userName)}}</td>
      <td>${{(r.followers||0).toLocaleString()}}</td>
      <td>${{r.score}}/4</td>
      <td><span class="signal ${{r.A?'signal-on':'signal-off'}}">${{r.A?'✓':'·'}}</span></td>
      <td><span class="signal ${{r.B?'signal-on':'signal-off'}}">${{r.B?'✓':'·'}}</span></td>
      <td><span class="signal ${{r.C?'signal-on':'signal-off'}}">${{r.C?'✓':'·'}}</span></td>
      <td><span class="signal ${{r.D?'signal-on':'signal-off'}}">${{r.D?'✓':'·'}}</span></td>
      <td class="tier-${{r.tier.toLowerCase()}}">${{r.tier}}</td>
      <td style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${{esc(r.bio)}}">${{esc(r.bio)}}</td>
      <td>${{r.is_noise ? esc(r.noise_reason) : ''}}</td>
    </tr>
  `).join('');
}}

function esc(s) {{ return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}

document.querySelectorAll('th[data-col]').forEach(th => {{
  th.addEventListener('click', () => {{
    const col = th.dataset.col;
    if (sortCol === col) sortDir *= -1; else {{ sortCol = col; sortDir = -1; }}
    render();
  }});
}});

document.querySelectorAll('.filter-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    filterTier = btn.dataset.tier;
    render();
  }});
}});

document.getElementById('search').addEventListener('input', e => {{ searchText = e.target.value; render(); }});
document.getElementById('hideNoise').addEventListener('change', e => {{ hideNoise = e.target.checked; render(); }});

function exportCSV() {{
  const headers = ['Priority','Name','Handle','Followers','Score','A','B','C','D','Tier','Bio','Email','Website','Noise'];
  const csvRows = [headers.join(',')];
  DATA.forEach(r => {{
    csvRows.push([r.priority,`"${{r.name}}"`,r.userName,r.followers,r.score,r.A?1:0,r.B?1:0,r.C?1:0,r.D?1:0,r.tier,`"${{(r.bio||'').replace(/"/g,'""')}}"`,r.email,r.website,r.noise_reason].join(','));
  }});
  const blob = new Blob([csvRows.join('\\n')], {{type:'text/csv'}});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'outreach-tracker.csv'; a.click();
}}

render();
</script>
</body>
</html>"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"Tracker written to {output_path}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate outreach tracker HTML')
    parser.add_argument('--input', nargs='+', required=True, help='Input xlsx file(s)')
    parser.add_argument('--output', default='tracker.html', help='Output HTML file')
    args = parser.parse_args()

    entries = process_xlsx(args.input)
    generate_html(entries, args.output)
