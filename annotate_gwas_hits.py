import os
import pandas as pd
import argparse
import html
import re
from datetime import datetime

def parse_bbcode_links(text, locuszoom_id=None, is_html=True):
    """Converts [url=LINK]TEXT[/url] to HTML or clean text, handling locuszoom_id."""
    pattern = re.compile(r'\[url=(.*?)\](.*?)\[/url\]')
    
    def replace(match):
        url = match.group(1)
        content = match.group(2)
        if "locuszoom.org" in url and locuszoom_id:
            url = re.sub(r'/gwas/\d+/', f'/gwas/{locuszoom_id}/', url)
        return f"<a class='location-link' href='{url}' target='_blank'>{content}</a>" if is_html else content

    return pattern.sub(replace, text)

def generate_annotated_html(gene_info, elements, output_file, threshold, locuszoom_id=None):
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("<!DOCTYPE html>\n<html>\n<head>\n")
        f.write('<meta charset="UTF-8">\n')
        f.write(f"<title>GWAS Annotated Elements for {gene_info['symbol']}</title>\n")
        f.write("<style>\n")
        f.write("body { font-family: sans-serif; margin: 20px; line-height: 1.6; color: #333; }\n")
        f.write("h1 { color: #2c3e50; }\n")
        f.write(".metadata { background: #f8f9fa; padding: 10px; border-radius: 4px; margin-bottom: 20px; }\n")
        f.write("table { border-collapse: collapse; width: 100%; margin-top: 10px; min-width: 1200px; }\n")
        f.write("th, td { text-align: left; padding: 12px; border-bottom: 1px solid #ddd; vertical-align: top; }\n")
        f.write("th { background-color: #f2f2f2; position: sticky; top: 0; z-index: 10; }\n")
        f.write("tr:hover { background-color: #f5f5f5; }\n")
        f.write(".table-wrapper { overflow-x: auto; border: 1px solid #eee; border-radius: 8px; }\n")
        f.write(".gene-section { margin-bottom: 40px; border: 1px solid #eee; padding: 20px; border-radius: 8px; background: #fff; }\n")
        f.write(".ghid { font-family: monospace; font-weight: bold; color: #e67e22; white-space: nowrap; }\n")
        f.write(".location-link, .gene-link { color: #3498db; text-decoration: none; }\n")
        f.write(".elite-yes { color: #27ae60; font-weight: bold; }\n")
        f.write(".gwas-hit { background: #ffecb3; font-weight: bold; border: 1px solid #ffc107; padding: 2px 6px; border-radius: 4px; color: #856404; }\n")
        f.write(".tfbs-container { max-height: 100px; overflow-y: auto; display: flex; flex-wrap: wrap; gap: 4px; padding: 5px; border: 1px solid #fafafa; border-radius: 4px; background: #fcfcfc; min-width: 200px; }\n")
        f.write(".tfbs-pill { background: #e1f5fe; color: #0277bd; padding: 2px 8px; border-radius: 12px; font-size: 0.8em; border: 1px solid #b3e5fc; white-space: nowrap; }\n")
        f.write("th.sortable { cursor: pointer; position: relative; padding-right: 25px !important; }\n")
        f.write("th.sortable:after { content: ' \\21D5'; position: absolute; right: 8px; opacity: 0.3; }\n")
        f.write("th.sorted-asc:after { content: ' \\2191'; opacity: 1; color: #3498db; }\n")
        f.write("th.sorted-desc:after { content: ' \\2193'; opacity: 1; color: #3498db; }\n")
        f.write("th.sortable:hover { background-color: #eef; }\n")
        f.write("</style>\n")
        f.write("<script>\n")
        f.write("function sortTable(n) {\n")
        f.write("  const table = document.querySelector('table');\n")
        f.write("  const tbody = table.tBodies[0];\n")
        f.write("  const rows = Array.from(tbody.rows);\n")
        f.write("  const header = table.rows[0].cells[n];\n")
        f.write("  const isCurrentlyAsc = header.classList.contains('sorted-asc');\n")
        f.write("  Array.from(table.rows[0].cells).forEach(th => {\n")
        f.write("    if(th.classList.contains('sortable')) th.classList.remove('sorted-asc', 'sorted-desc');\n")
        f.write("  });\n")
        f.write("  rows.sort((a, b) => {\n")
        f.write("    let x = a.cells[n].innerText.trim();\n")
        f.write("    let y = b.cells[n].innerText.trim();\n")
        f.write("    if (x === y) return 0;\n")
        f.write("    const xNum = parseFloat(x);\n")
        f.write("    const yNum = parseFloat(y);\n")
        f.write("    const isXNum = !isNaN(xNum) && /^-?\\d*\\.?\\d+$/.test(x);\n")
        f.write("    const isYNum = !isNaN(yNum) && /^-?\\d*\\.?\\d+$/.test(y);\n")
        f.write("    let cmp;\n")
        f.write("    if (isXNum && isYNum) cmp = xNum - yNum;\n")
        f.write("    else cmp = x.localeCompare(y, undefined, {numeric: true});\n")
        f.write("    return isCurrentlyAsc ? -cmp : cmp;\n")
        f.write("  });\n")
        f.write("  header.classList.add(isCurrentlyAsc ? 'sorted-desc' : 'sorted-asc');\n")
        f.write("  rows.forEach(row => tbody.appendChild(row));\n")
        f.write("}\n")
        f.write("</script>\n")
        f.write("</head>\n<body>\n")
        
        f.write(f"<h1>GWAS Annotated Elements: {html.escape(gene_info['symbol'])}</h1>\n")
        f.write("<div class='metadata'>\n")
        f.write(f"<p><strong>Gene:</strong> {html.escape(gene_info['name'])}</p>\n")
        f.write(f"<p><strong>Significance Threshold:</strong> -log10(P) &ge; {threshold}</p>\n")
        f.write("</div>\n")

        f.write("<div class='gene-section'><div class='table-wrapper'>\n")
        f.write("<table><thead>\n")
        f.write("<tr>")
        cols = ["GHID", "GWAS Hit", "Lead SNP", "-log10P", "Type", "Elite", "Association", "Location", "TFBSs"]
        for i, col in enumerate(cols):
            sort_attr = f" class='sortable' onclick='sortTable({i})'" if col != "TFBSs" else ""
            f.write(f"<th{sort_attr}>{col}</th>")
        f.write("</tr>\n")
        f.write("</thead><tbody>\n")
        
        for _, el in elements.iterrows():
            is_hit = el['GWAS_Log10P'] >= threshold
            hit_badge = "<span class='gwas-hit'>YES</span>" if is_hit else "-"
            elite_class = "elite-yes" if str(el['Elite']).lower() == "elite" else "elite-no"
            location_html = parse_bbcode_links(el['Location'], locuszoom_id=locuszoom_id, is_html=True)
            
            tfbss = str(el.get('TFBSs', 'None'))
            tfbs_html = ""
            if tfbss and tfbss != "None" and tfbss != "nan":
                pills = [f"<span class='tfbs-pill'>{html.escape(t.strip())}</span>" for t in tfbss.split(',')]
                tfbs_html = f"<div class='tfbs-container'>{''.join(pills)}</div>"
            else:
                tfbs_html = "-"

            f.write("<tr>\n")
            f.write(f"<td><span class='ghid'>{html.escape(str(el['GHID']))}</span></td>\n")
            f.write(f"<td>{hit_badge}</td>\n")
            f.write(f"<td>{html.escape(str(el['GWAS_Lead_SNP']))}</td>\n")
            f.write(f"<td>{el['GWAS_Log10P']:.4f}</td>\n")
            f.write(f"<td>{html.escape(str(el['GHtype']))}</td>\n")
            f.write(f"<td><span class='{elite_class}'>{html.escape(str(el['Elite']))}</span></td>\n")
            f.write(f"<td>{html.escape(str(el.get('Association', '-')))}</td>\n")
            f.write(f"<td>{location_html}</td>\n")
            f.write(f"<td>{tfbs_html}</td>\n")
            f.write("</tr>\n")
        
        f.write("</tbody></table></div></div></body></html>\n")

def main():
    parser = argparse.ArgumentParser(description="Annotate regulatory elements with GWAS summary statistics.")
    parser.add_argument("-d", "--dir", required=True, help="Directory containing gene_regulatory_elements_*.csv files.")
    parser.add_argument("-g", "--gwas", required=True, help="GWAS summary statistics file (regenie format).")
    parser.add_argument("-t", "--threshold", type=float, default=7.301, help="Significance threshold for -log10(P) (default: 7.301 for 5e-8).")
    parser.add_argument("-l", "--locuszoom", help="GWAS ID for LocusZoom links.")
    parser.add_argument("--qc-variants", help="Optional path to a file containing a list of QC-passed variant IDs.")
    args = parser.parse_args()

    if not os.path.exists(args.dir):
        print(f"Error: Directory {args.dir} not found.")
        return

    # 0. Load QC Variants if provided
    qc_set = None
    if args.qc_variants:
        if os.path.exists(args.qc_variants):
            print(f"Loading QC variants from {args.qc_variants}...")
            # Loading into a set for O(1) lookup
            qc_df = pd.read_csv(args.qc_variants, sep=r'\s+')
            # Find the ID column (usually 'ID' or first column)
            id_col = 'ID' if 'ID' in qc_df.columns else qc_df.columns[0]
            qc_set = set(qc_df[id_col])
            print(f"  Loaded {len(qc_set)} approved variants.")
        else:
            print(f"Warning: QC variants file {args.qc_variants} not found. Proceeding without QC filter.")

    csv_files = [f for f in os.listdir(args.dir) if f.startswith('gene_regulatory_elements_') and f.endswith('.csv')]
    if not csv_files:
        print("No CSV files found in the directory.")
        return

    regions = []
    all_dfs = {}
    coord_pattern = re.compile(r'chrom=([\w\d]+)&start=(\d+)&end=(\d+)')

    for f in csv_files:
        path = os.path.join(args.dir, f)
        df = pd.read_csv(path)
        all_dfs[f] = df
        for _, row in df.iterrows():
            loc_str = str(row['Location'])
            match = coord_pattern.search(loc_str)
            if match:
                regions.append({
                    'chrom': match.group(1).replace('chr', ''),
                    'start': int(match.group(2)),
                    'end': int(match.group(3)),
                    'ghid': row['GHID'],
                    'file': f
                })
            else:
                plain_match = re.search(r'chr([\w\d]+):(\d+)-(\d+)', loc_str)
                if plain_match:
                    regions.append({
                        'chrom': plain_match.group(1),
                        'start': int(plain_match.group(2)),
                        'end': int(plain_match.group(3)),
                        'ghid': row['GHID'],
                        'file': f
                    })
    
    unique_chroms = set(r['chrom'] for r in regions)
    print(f"Tracking {len(regions)} elements across {len(unique_chroms)} chromosomes...")

    print(f"Reading GWAS file: {args.gwas}...")
    hit_map = {r['ghid']: {'snp': 'None', 'log10p': 0.0} for r in regions}

    chunk_size = 200000
    try:
        for chunk in pd.read_csv(args.gwas, sep=r'\s+', chunksize=chunk_size, usecols=['CHROM', 'GENPOS', 'ID', 'LOG10P']):
            chunk['CHROM'] = chunk['CHROM'].astype(str).str.replace('chr', '')
            filtered_chunk = chunk[chunk['CHROM'].isin(unique_chroms)]
            
            # Apply QC filter if set provided
            if qc_set is not None:
                filtered_chunk = filtered_chunk[filtered_chunk['ID'].isin(qc_set)]

            if filtered_chunk.empty: continue

            for region in regions:
                ghid = region['ghid']
                mask = (filtered_chunk['CHROM'] == region['chrom']) & \
                       (filtered_chunk['GENPOS'] >= region['start']) & \
                       (filtered_chunk['GENPOS'] <= region['end'])
                
                snps = filtered_chunk[mask]
                if not snps.empty:
                    max_idx = snps['LOG10P'].idxmax()
                    lead_row = snps.loc[max_idx]
                    if lead_row['LOG10P'] > hit_map[ghid]['log10p']:
                        hit_map[ghid] = {'snp': lead_row['ID'], 'log10p': lead_row['LOG10P']}
    except Exception as e:
        print(f"Error reading GWAS file: {e}")
        return

    print("\nUpdating reports...")
    for filename, df in all_dfs.items():
        df['GWAS_Lead_SNP'] = df['GHID'].map(lambda x: hit_map[x]['snp'])
        df['GWAS_Log10P'] = df['GHID'].map(lambda x: hit_map[x]['log10p'])
        df.to_csv(os.path.join(args.dir, filename), index=False)
        gene_symbol = str(df['Symbol'].iloc[0])
        gene_name = str(df['Name'].iloc[0])
        gene_info = {'symbol': gene_symbol, 'name': gene_name}
        html_out = os.path.join(args.dir, f"{gene_symbol}_annotated.html")
        generate_annotated_html(gene_info, df, html_out, args.threshold, args.locuszoom)
        print(f"  -> {html_out}")

    print("\nAnnotation complete.")

if __name__ == "__main__":
    main()
