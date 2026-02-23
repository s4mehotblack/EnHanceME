import os
import re
import csv
import argparse
from collections import defaultdict
import html

def parse_bbcode_links(text, locuszoom_id=None, is_html=True):
    """Converts [url=LINK]TEXT[/url] to HTML or clean text, handling locuszoom_id."""
    pattern = re.compile(r'\[url=(.*?)\](.*?)\[/url\]')
    
    def replace(match):
        url = match.group(1)
        content = match.group(2)
        
        if "locuszoom.org" in url:
            if not locuszoom_id:
                return content
            # Update ID in the URL if provided
            url = re.sub(r'/gwas/\d+/', f'/gwas/{locuszoom_id}/', url)
        
        if is_html:
            return f"<a class='location-link' href='{url}' target='_blank'>{content}</a>"
        else:
            # For text report, strip tags and just return the content
            return content

    return pattern.sub(replace, text)

def generate_html_report(results, candidates, search_mode, expand, output_file, locuszoom_id=None):
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("<!DOCTYPE html>\n<html>\n<head>\n")
        f.write('<meta charset="UTF-8">\n')
        f.write("<title>Gene Binding Site Report</title>\n")
        f.write("<style>\n")
        f.write("body { font-family: sans-serif; margin: 20px; line-height: 1.6; color: #333; }\n")
        f.write("h1 { color: #2c3e50; }\n")
        f.write(".metadata { background: #f8f9fa; padding: 10px; border-radius: 4px; margin-bottom: 20px; }\n")
        f.write("table { border-collapse: collapse; width: 100%; margin-top: 10px; min-width: 1000px; }\n")
        f.write("th, td { text-align: left; padding: 12px; border-bottom: 1px solid #ddd; vertical-align: top; }\n")
        f.write("th { background-color: #f2f2f2; position: sticky; top: 0; z-index: 10; }\n")
        f.write("tr:hover { background-color: #f5f5f5; }\n")
        f.write(".table-wrapper { overflow-x: auto; border: 1px solid #eee; border-radius: 8px; }\n")
        f.write(".gene-section { margin-bottom: 40px; border: 1px solid #eee; padding: 20px; border-radius: 8px; background: #fff; }\n")
        f.write(".ghid { font-family: monospace; font-weight: bold; color: #e67e22; white-space: nowrap; }\n")
        f.write(".location-link, .gene-link { color: #3498db; text-decoration: none; }\n")
        f.write(".location-link:hover, .gene-link:hover { text-decoration: underline; }\n")
        f.write(".elite-yes { color: #27ae60; font-weight: bold; }\n")
        f.write(".elite-no { color: #95a5a6; }\n")
        f.write(".tfbs-container { max-height: 150px; overflow-y: auto; display: flex; flex-wrap: wrap; gap: 4px; padding: 5px; border: 1px solid #fafafa; border-radius: 4px; background: #fcfcfc; min-width: 250px; }\n")
        f.write(".tfbs-pill { background: #e1f5fe; color: #0277bd; padding: 2px 8px; border-radius: 12px; font-size: 0.8em; border: 1px solid #b3e5fc; white-space: nowrap; }\n")
        f.write("th.sortable { cursor: pointer; position: relative; padding-right: 25px !important; }\n")
        f.write("th.sortable:after { content: ' \\21D5'; position: absolute; right: 8px; opacity: 0.3; }\n")
        f.write("th.sorted-asc:after { content: ' \\2191'; opacity: 1; color: #3498db; }\n")
        f.write("th.sorted-desc:after { content: ' \\2193'; opacity: 1; color: #3498db; }\n")
        f.write("th.sortable:hover { background-color: #eef; }\n")
        f.write("</style>\n")
        f.write("<script>\n")
        f.write("function sortTable(n, tableId) {\n")
        f.write("  const table = document.getElementById(tableId).querySelector('table');\n")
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
        
        f.write("<h1>Gene Binding Site Report</h1>\n")
        f.write("<div class='metadata'>\n")
        f.write(f"<p><strong>Search Mode:</strong> {html.escape(search_mode)}</p>\n")
        f.write(f"<p><strong>Date:</strong> {os.popen('date').read().strip()}</p>\n")
        f.write("</div>\n")

        found_any = False
        for gene in sorted(candidates):
            matches = results[gene]
            if not matches:
                continue
            
            found_any = True
            gene_url = f"https://www.genecards.org/cgi-bin/carddisp.pl?gene={gene}"
            section_id = f"gene_{html.escape(gene)}"
            f.write(f"<div class='gene-section' id='{section_id}'>\n")
            f.write(f"<h2>Binding Gene: <a class='gene-link' href='{html.escape(gene_url)}' target='_blank'>{html.escape(gene)}</a></h2>\n")
            
            if expand:
                f.write("<div class='table-wrapper'>\n")
                f.write("<table>\n")
                f.write("<thead>\n")
                f.write("<tr>")
                cols = ["Target Gene", "GHID", "Type", "Score", "Elite", "Location", "External Links", "TFBSs"]
                for i, col in enumerate(cols):
                    sort_attr = f" class='sortable' onclick=\"sortTable({i}, '{section_id}')\"" if col != "TFBSs" else ""
                    f.write(f"<th{sort_attr}>{col}</th>")
                f.write("</tr>\n")
                f.write("</thead>\n")
                f.write("<tbody>\n")
                
                grouped = defaultdict(list)
                for m in matches:
                    grouped[m['target']].append(m)
                
                for target, elements in sorted(grouped.items()):
                    target_url = f"https://www.genecards.org/cgi-bin/carddisp.pl?gene={target}"
                    seen_ghids = set()
                    for el in elements:
                        if el['ghid'] in seen_ghids:
                            continue
                        seen_ghids.add(el['ghid'])
                        
                        elite_class = "elite-yes" if el['elite'].lower() == "elite" else "elite-no"
                        location_html = parse_bbcode_links(el['location'], locuszoom_id=locuszoom_id, is_html=True)
                        external_links_html = parse_bbcode_links(el['external'], locuszoom_id=locuszoom_id, is_html=True)
                        
                        # Format TFBSs as pills
                        tfbss = el.get('tfbss', 'N/A')
                        tfbs_html = ""
                        if tfbss and tfbss != "N/A" and tfbss != "None":
                            pills = [f"<span class='tfbs-pill'>{html.escape(t.strip())}</span>" for t in tfbss.split(',')]
                            tfbs_html = f"<div class='tfbs-container'>{''.join(pills)}</div>"
                        else:
                            tfbs_html = html.escape(tfbss)

                        f.write(f"<tr>\n")
                        f.write(f"<td><strong><a class='gene-link' href='{html.escape(target_url)}' target='_blank'>{html.escape(target)}</a></strong></td>\n")
                        f.write(f"<td><span class='ghid'>{html.escape(el['ghid'])}</span></td>\n")
                        f.write(f"<td>{html.escape(el['type'])}</td>\n")
                        f.write(f"<td>{html.escape(el['score'])}</td>\n")
                        f.write(f"<td><span class='{elite_class}'>{html.escape(el['elite'])}</span></td>\n")
                        f.write(f"<td>{location_html}</td>\n")
                        f.write(f"<td>{external_links_html}</td>\n")
                        f.write(f"<td>{tfbs_html}</td>\n")
                        f.write(f"</tr>\n")
                f.write("</tbody>\n")
                f.write("</table>\n")
                f.write("</div>\n")
            else:
                # Format for summary view
                linked_targets = []
                for target in sorted(matches):
                    t_url = f"https://www.genecards.org/cgi-bin/carddisp.pl?gene={target}"
                    linked_targets.append(f"<a class='gene-link' href='{html.escape(t_url)}' target='_blank'>{html.escape(target)}</a>")
                
                target_list_html = ", ".join(linked_targets)
                f.write(f"<p>Found in {len(matches)} other gene files: {target_list_html}</p>\n")
            
            f.write("</div>\n")

        if not found_any:
            f.write("<p>No matches found among the candidate list.</p>\n")

        f.write("</body>\n</html>\n")

def main():
    parser = argparse.ArgumentParser(description="Analyze gene interactions in regulatory elements.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-i", "--input", help="Path to candidate genes file.")
    group.add_argument("-g", "--gene", help="Single gene symbol to analyze.")
    parser.add_argument("-d", "--dir", required=True, help="Directory containing regulatory element CSV files.")
    parser.add_argument("-o", "--output", help="Output report file path.")
    parser.add_argument("--expand", action="store_true", help="Output details of promoters/enhancers for each match.")
    parser.add_argument("--all-columns", action="store_true", help="Search all CSV columns (mimics grep).")
    parser.add_argument("--html", action="store_true", help="Generate an HTML report instead of plain text.")
    parser.add_argument("-l", "--locuszoom", help="LocusZoom GWAS ID for location links.")
    args = parser.parse_args()

    search_dir = args.dir
    if not os.path.exists(search_dir):
        print(f"Error: Search directory {search_dir} not found.")
        return

    # Load candidate genes and determine output prefix
    if args.input:
        if not os.path.exists(args.input):
            print(f"Error: {args.input} not found.")
            return
        with open(args.input, 'r') as f:
            candidates = [line.strip() for line in f if line.strip()]
        prefix = os.path.splitext(os.path.basename(args.input))[0]
    else:
        candidates = [args.gene]
        prefix = args.gene
    
    if args.output:
        output_file = args.output
    else:
        extension = 'html' if args.html else 'txt'
        output_file = f"{prefix}_binding_report.{extension}"

    print(f"Loaded {len(candidates)} candidate genes.")

    # If HTML is requested, we default to expanded view unless specified otherwise
    collect_details = args.expand or args.html
    
    results = {gene: [] for gene in candidates}
    filename_pattern = re.compile(r'gene_regulatory_elements_(.+)\.csv')
    csv_files = [f for f in os.listdir(search_dir) if f.endswith('.csv')]
    
    search_mode = "All Columns (mimics grep)" if args.all_columns else "TFBSs Column Only"
    print(f"Analyzing {len(csv_files)} regulatory element files... (Mode: {search_mode})")

    for filename in csv_files:
        match = filename_pattern.match(filename)
        if not match:
            continue
            
        target_gene = match.group(1)
        file_path = os.path.join(search_dir, filename)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if args.all_columns:
                        search_content = " ".join(row.values())
                    else:
                        search_content = row.get('TFBSs', '')
                    
                    for candidate in candidates:
                        if candidate == target_gene:
                            continue
                        
                        if candidate in search_content:
                            if collect_details:
                                results[candidate].append({
                                    'target': target_gene,
                                    'ghid': row.get('GHID', 'N/A'),
                                    'type': row.get('GHtype', 'N/A'),
                                    'score': row.get('Score', 'N/A'),
                                    'elite': row.get('Elite', 'N/A'),
                                    'location': row.get('Location', 'N/A'),
                                    'external': row.get('External Links', 'N/A'),
                                    'tfbss': row.get('TFBSs', 'N/A')
                                })
                            else:
                                if target_gene not in results[candidate]:
                                    results[candidate].append(target_gene)
        except Exception as e:
            print(f"Error reading {filename}: {e}")

    if args.html:
        generate_html_report(results, candidates, search_mode, collect_details, output_file, locuszoom_id=args.locuszoom)
    else:
        # Generate text report logic...
        report_lines = []
        report_lines.append("--- Gene Binding Site Report ---")
        report_lines.append(f"Search Mode: {search_mode}")
        report_lines.append("Format: Binding Gene -> Matches\n")
        
        found_any = False
        for gene in sorted(candidates):
            matches = results[gene]
            if matches:
                found_any = True
                if collect_details:
                    report_lines.append(f"== {gene} ==")
                    grouped = defaultdict(list)
                    for m in matches:
                        grouped[m['target']].append(m)
                    for target, elements in sorted(grouped.items()):
                        report_lines.append(f"  Target: {target}")
                        seen_ghids = set()
                        for el in elements:
                            if el['ghid'] in seen_ghids:
                                continue
                            seen_ghids.add(el['ghid'])
                            
                            clean_loc = parse_bbcode_links(el['location'], locuszoom_id=args.locuszoom, is_html=False)
                            clean_ext = parse_bbcode_links(el['external'], locuszoom_id=args.locuszoom, is_html=False)
                            
                            report_lines.append(f"    - {el['ghid']} ({el['type']})")
                            report_lines.append(f"      Score: {el['score']} | Elite: {el['elite']}")
                            report_lines.append(f"      Location: {clean_loc}")
                            report_lines.append(f"      External: {clean_ext}")
                            report_lines.append(f"      TFBSs: {el['tfbss']}")
                    report_lines.append("")
                else:
                    line = f"{gene}: found in {len(matches)} other gene files: {', '.join(sorted(matches))}"
                    report_lines.append(line)

        if not found_any:
            report_lines.append("No matches found among the candidate list.")
        
        report_content = "\n".join(report_lines)
        print("\n" + report_content)
        with open(output_file, 'w') as f:
            f.write(report_content)

    print(f"\nReport saved to {output_file}")

if __name__ == "__main__":
    main()
