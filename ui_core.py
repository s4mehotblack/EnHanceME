import os
import html
import re
import pandas as pd
from datetime import datetime

# Global configuration for columns
COLUMN_REGISTRY = {
    'Symbol': {'label': 'Gene', 'numeric': False, 'is_optional': False},
    'GHID': {'label': 'GHID', 'numeric': False, 'is_optional': False, 'class': 'ghid'},
    'GWAS_Hit': {'label': 'GWAS Hit', 'numeric': False, 'is_optional': True},
    'GWAS_Lead_SNP': {'label': 'Lead SNP', 'numeric': False, 'is_optional': True},
    'GWAS_Log10P': {'label': '-log10P', 'numeric': True, 'is_optional': True},
    'GHtype': {'label': 'Type', 'numeric': False, 'is_optional': False},
    'Score': {'label': 'Score', 'numeric': True, 'is_optional': False},
    'Elite': {'label': 'Elite', 'numeric': False, 'is_optional': False},
    'Association': {'label': 'Association Evidence', 'numeric': False, 'is_optional': True},
    'Location': {'label': 'Location', 'numeric': False, 'is_optional': False},
    'External Links': {'label': 'External Links', 'numeric': False, 'is_optional': False},
    'TFBSs': {'label': 'TFBSs', 'numeric': False, 'is_optional': False},
}

def parse_bbcode_links(text, locuszoom_id=None, is_html=True):
    if not isinstance(text, str):
        return "-"
    pattern = re.compile(r'\[url=(.*?)\](.*?)\[/url\]')
    
    def replace(match):
        url = match.group(1)
        content = match.group(2)
        if "locuszoom.org" in url:
            if not locuszoom_id: return content
            url = re.sub(r'/gwas/\d+/', f'/gwas/{locuszoom_id}/', url)
        return f"<a class='location-link' href='{url}' target='_blank'>{content}</a>" if is_html else content

    return pattern.sub(replace, text)

class ReportEngine:
    @staticmethod
    def get_css():
        return """
body { font-family: sans-serif; margin: 20px; line-height: 1.6; color: #333; }
h1 { color: #2c3e50; }
.metadata { background: #f8f9fa; padding: 15px; border-radius: 4px; margin-bottom: 20px; }
.filters { background: #eef2f7; padding: 15px; border-radius: 4px; margin-bottom: 20px; display: flex; flex-wrap: wrap; gap: 20px; align-items: center; border: 1px solid #d1d9e1; }
.filter-group { display: flex; align-items: center; gap: 10px; }
.filter-input { padding: 6px 10px; border: 1px solid #ccc; border-radius: 4px; font-size: 14px; }
table { border-collapse: collapse; width: 100%; margin-top: 10px; min-width: 1000px; }
th, td { text-align: left; padding: 12px; border-bottom: 1px solid #ddd; vertical-align: top; }
th { background-color: #f2f2f2; position: sticky; top: 0; z-index: 10; }
tr:hover { background-color: #f5f5f5; }
.table-wrapper { overflow-x: auto; border: 1px solid #eee; border-radius: 8px; background: #fff; }
.gene-section { margin-bottom: 40px; border: 1px solid #eee; padding: 20px; border-radius: 8px; background: #fff; }
.ghid { font-family: monospace; font-weight: bold; color: #e67e22; white-space: nowrap; }
.location-link, .gene-link { color: #3498db; text-decoration: none; }
.location-link:hover, .gene-link:hover { text-decoration: underline; }
.elite-yes { color: #27ae60; font-weight: bold; }
.elite-no { color: #95a5a6; }
.gwas-hit { background: #ffecb3; font-weight: bold; border: 1px solid #ffc107; padding: 2px 6px; border-radius: 4px; color: #856404; }
.tfbs-container { max-height: 150px; overflow-y: auto; display: flex; flex-wrap: wrap; gap: 4px; padding: 5px; border: 1px solid #fafafa; border-radius: 4px; background: #fcfcfc; min-width: 250px; }
.tfbs-pill { background: #e1f5fe; color: #0277bd; padding: 2px 8px; border-radius: 12px; font-size: 0.8em; border: 1px solid #b3e5fc; white-space: nowrap; }
th.sortable { cursor: pointer; position: relative; padding-right: 25px !important; }
th.sortable:after { content: ' \\21D5'; position: absolute; right: 8px; opacity: 0.3; }
th.sorted-asc:after { content: ' \\2191'; opacity: 1; color: #3498db; }
th.sorted-desc:after { content: ' \\2193'; opacity: 1; color: #3498db; }
th.sortable:hover { background-color: #eef; }
"""

    @staticmethod
    def get_js():
        return r"""
function updateURL() {
  const params = new URLSearchParams();
  const threshold = document.getElementById('gwas-threshold');
  if (threshold) params.set('min_log10p', threshold.value);
  
  const tf = document.getElementById('tf-filter').value;
  if (tf) params.set('tf', tf);
  
  const hitsOnly = document.getElementById('show-only-hits');
  if (hitsOnly && hitsOnly.checked) params.set('hits_only', '1');
  
  const newurl = window.location.protocol + "//" + window.location.host + window.location.pathname + '?' + params.toString();
  window.history.replaceState({path:newurl},'',newurl);
}

function filterTable() {
  const thresholdInput = document.getElementById('gwas-threshold');
  const threshold = thresholdInput ? parseFloat(thresholdInput.value) : -999;
  const tfInput = document.getElementById('tf-filter').value.toLowerCase().trim();
  const showOnlyHits = document.getElementById('show-only-hits') ? document.getElementById('show-only-hits').checked : false;
  
  // Split TF filter by commas for multi-search
  const tfFilters = tfInput.split(',').map(s => s.trim()).filter(s => s !== "");
  
  const table = document.querySelector('table');
  if (!table) return;
  const rows = Array.from(table.tBodies[0].rows);
  
  rows.forEach(row => {
    const log10p = parseFloat(row.getAttribute('data-log10p')) || 0;
    const tfbs = row.getAttribute('data-tfbs').toLowerCase();
    const hitCell = row.querySelector('.gwas-hit-cell');
    
    const isHit = !isNaN(threshold) && log10p >= threshold;
    if (hitCell) hitCell.innerHTML = isHit ? "<span class='gwas-hit'>YES</span>" : "-";
    
    // Multi-TF logic (OR logic: show if it matches ANY of the entered TFs)
    const matchesTF = tfFilters.length === 0 || tfFilters.some(filter => tfbs.includes(filter));
    const matchesHitFilter = !showOnlyHits || isHit;
    
    row.style.display = (matchesTF && matchesHitFilter) ? "" : "none";
  });
  updateURL();
}

function loadStateFromURL() {
  const params = new URLSearchParams(window.location.search);
  
  if (params.has('min_log10p')) {
    const input = document.getElementById('gwas-threshold');
    if (input) input.value = params.get('min_log10p');
  }
  if (params.has('tf')) {
    document.getElementById('tf-filter').value = params.get('tf');
  }
  if (params.has('hits_only')) {
    const check = document.getElementById('show-only-hits');
    if (check) check.checked = true;
  }
  filterTable();
}

function sortTable(n) {
  const table = document.querySelector('table');
  const tbody = table.tBodies[0];
  const rows = Array.from(tbody.rows);
  const header = table.rows[0].cells[n];
  const isCurrentlyAsc = header.classList.contains('sorted-asc');
  
  Array.from(table.rows[0].cells).forEach(th => {
    if(th.classList.contains('sortable')) th.classList.remove('sorted-asc', 'sorted-desc');
  });
  
  rows.sort((a, b) => {
    let x = a.cells[n].innerText.trim();
    let y = b.cells[n].innerText.trim();
    if (x === y) return 0;
    const xNum = parseFloat(x);
    const yNum = parseFloat(y);
    const isXNum = !isNaN(xNum) && /^-?\d*\.?\d+$/.test(x);
    const isYNum = !isNaN(yNum) && /^-?\d*\.?\d+$/.test(y);
    let cmp;
    if (isXNum && isYNum) cmp = xNum - yNum;
    else cmp = x.localeCompare(y, undefined, {numeric: true});
    return isCurrentlyAsc ? -cmp : cmp;
  });
  
  header.classList.add(isCurrentlyAsc ? 'sorted-desc' : 'sorted-asc');
  rows.forEach(row => tbody.appendChild(row));
}

window.onload = loadStateFromURL;
"""

    @staticmethod
    def render_tfbs(tfbs_str):
        if not tfbs_str or str(tfbs_str).lower() in ['none', 'nan', '-']:
            return "-"
        pills = [f"<span class='tfbs-pill'>{html.escape(t.strip())}</span>" for t in str(tfbs_str).split(',')]
        return f"<div class='tfbs-container'>{''.join(pills)}</div>"

    @staticmethod
    def render_row(row, active_cols, locuszoom_id, gwas_threshold=7.301):
        log10p = row.get('GWAS_Log10P', 0)
        if pd.isna(log10p): log10p = 0
        
        tfbs_raw = str(row.get('TFBSs', '')).replace('"', "'")
        if pd.isna(tfbs_raw): tfbs_raw = ""
        
        row_attrs = f"data-log10p='{log10p}' data-tfbs=\"{html.escape(tfbs_raw)}\""
        cells = []
        for col_id in active_cols:
            val = row.get(col_id, "-")
            if pd.isna(val): val = "-"
            
            if col_id == 'GHID':
                cells.append(f"<td><span class='ghid'>{html.escape(str(val))}</span></td>")
            elif col_id == 'GWAS_Hit':
                badge = "<span class='gwas-hit'>YES</span>" if log10p >= gwas_threshold else "-"
                cells.append(f"<td class='gwas-hit-cell'>{badge}</td>")
            elif col_id == 'GWAS_Log10P':
                try:
                    num = float(val)
                    cells.append(f"<td>{num:.4f}</td>")
                except:
                    cells.append("<td>-</td>")
            elif col_id == 'Elite':
                cls = "elite-yes" if str(val).lower() == "elite" else "elite-no"
                cells.append(f"<td><span class='{cls}'>{html.escape(str(val))}</span></td>")
            elif col_id in ['Location', 'External Links']:
                cells.append(f"<td>{parse_bbcode_links(val, locuszoom_id)}</td>")
            elif col_id == 'TFBSs':
                cells.append(f"<td>{ReportEngine.render_tfbs(val)}</td>")
            elif col_id == 'Symbol':
                url = f"https://www.genecards.org/cgi-bin/carddisp.pl?gene={val}"
                cells.append(f"<td><strong><a class='gene-link' href='{url}' target='_blank'>{html.escape(str(val))}</a></strong></td>")
            else:
                cells.append(f"<td>{html.escape(str(val))}</td>")
        return f"<tr {row_attrs}>{''.join(cells)}</tr>"

    @classmethod
    def generate_report(cls, data, title, metadata_items, output_file, locuszoom_id=None, gwas_threshold=7.301):
        if data is None or (isinstance(data, list) and len(data) == 0):
            return False
        
        sample_row = data[0] if isinstance(data, list) else data.iloc[0].to_dict()
        active_cols = []
        for col_id in COLUMN_REGISTRY.keys():
            if col_id in sample_row:
                active_cols.append(col_id)
        
        if 'GWAS_Log10P' in sample_row and 'GWAS_Hit' not in active_cols:
            idx = active_cols.index('GHID') + 1 if 'GHID' in active_cols else 0
            active_cols.insert(idx, 'GWAS_Hit')

        has_gwas = 'GWAS_Log10P' in sample_row

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("<!DOCTYPE html>\n<html>\n<head>\n<meta charset='UTF-8'>\n")
            f.write(f"<title>{html.escape(title)}</title>\n")
            f.write(f"<style>{cls.get_css()}</style>\n")
            f.write(f"<script>{cls.get_js()}</script>\n")
            f.write("</head>\n<body>\n")
            
            f.write(f"<h1>{html.escape(title)}</h1>\n")
            f.write("<div class='metadata'>\n")
            for label, val in metadata_items.items():
                # Skip threshold labels if they are being handled by dynamic filters
                if "Threshold" in label or "-log10(P)" in label:
                    continue
                f.write(f"<p><strong>{html.escape(label)}:</strong> {html.escape(str(val))}</p>\n")
            f.write("</div>\n")

            # Filters section
            f.write("<div class='filters'>\n")
            if has_gwas:
                f.write(f"<div class='filter-group'><label>Significance Threshold: -log10(P) &ge;</label>")
                f.write(f"<input type='number' id='gwas-threshold' class='filter-input' value='{gwas_threshold}' step='0.1' oninput='filterTable()'></div>\n")
                f.write(f"<div class='filter-group'><label><input type='checkbox' id='show-only-hits' onchange='filterTable()'> Show hits only</label></div>\n")
            
            f.write("<div class='filter-group'><label>Filter by TFs (comma separated):</label>")
            f.write("<input type='text' id='tf-filter' class='filter-input' placeholder='e.g. SOX6, GATA1' oninput='filterTable()'></div>\n")
            f.write("</div>\n")

            f.write("<div class='gene-section'><div class='table-wrapper'><table><thead><tr>\n")
            for i, col_id in enumerate(active_cols):
                label = COLUMN_REGISTRY[col_id]['label']
                sort_attr = f" class='sortable' onclick='sortTable({i})'" if col_id != 'TFBSs' else ""
                f.write(f"<th{sort_attr}>{label}</th>")
            f.write("</tr></thead><tbody>\n")

            if isinstance(data, pd.DataFrame):
                for _, row in data.iterrows():
                    f.write(cls.render_row(row, active_cols, locuszoom_id, gwas_threshold))
            else:
                for row in data:
                    f.write(cls.render_row(row, active_cols, locuszoom_id, gwas_threshold))

            f.write("</tbody></table></div></div></body></html>")
        return True
