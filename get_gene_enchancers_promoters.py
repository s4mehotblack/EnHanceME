import urllib.request
import pandas as pd
import time
import argparse
import os
import json
import re
import html
from datetime import datetime

def api_get(url, headers=None, verbose=False):
    """Lighter wrapper for API calls using urllib to avoid 'requests' library stalls."""
    req_headers = headers or {}
    if "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "application/json"
    
    try:
        req = urllib.request.Request(url, headers=req_headers)
        # Use a generous 60s timeout to prevent infinite hangs but allow for slow API responses
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.URLError as e:
        # Explicitly check for timeouts
        if isinstance(e.reason, TimeoutError):
            print(f"\n[!!!] TIMEOUT ERROR: The request to {url} timed out after 60 seconds.")
            print("      This element or gene may have missing information in the report.")
        else:
            if verbose:
                print(f"    API Call failed: {url} - Error: {e}")
        return None
    except Exception as e:
        if verbose:
            print(f"    Unexpected error in API Call: {url} - Error: {e}")
        return None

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
            return content

    return pattern.sub(replace, text)

def generate_gene_html_report(gene_info, elements, output_file, locuszoom_id=None):
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("<!DOCTYPE html>\n<html>\n<head>\n")
        f.write('<meta charset="UTF-8">\n')
        f.write(f"<title>Regulatory Elements for {gene_info['symbol']}</title>\n")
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
        
        f.write(f"<h1>Regulatory Elements for {html.escape(gene_info['symbol'])}</h1>\n")
        f.write("<div class='metadata'>\n")
        f.write(f"<p><strong>Full Name:</strong> {html.escape(gene_info['name'])}</p>\n")
        f.write(f"<p><strong>Location:</strong> chr{gene_info['chrom']}:{gene_info['start']}-{gene_info['end']}</p>\n")
        f.write(f"<p><strong>Date:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>\n")
        f.write("</div>\n")

        f.write("<div class='gene-section'>\n")
        f.write("<div class='table-wrapper'>\n")
        f.write("<table>\n")
        f.write("<thead>\n")
        f.write("<tr>")
        cols = ["GHID", "Type", "Score", "Elite", "Association Evidence", "Location", "External Links", "TFBSs"]
        for i, col in enumerate(cols):
            sort_attr = f" class='sortable' onclick='sortTable({i})'" if col != "TFBSs" else ""
            f.write(f"<th{sort_attr}>{col}</th>")
        f.write("</tr>\n")
        f.write("</thead>\n")
        f.write("<tbody>\n")
        
        for el in elements:
            elite_class = "elite-yes" if el['Elite'].lower() == "elite" else "elite-no"
            location_html = parse_bbcode_links(el['Location'], locuszoom_id=locuszoom_id, is_html=True)
            external_links_html = parse_bbcode_links(el['External Links'], locuszoom_id=locuszoom_id, is_html=True)
            
            # Format TFBSs as pills
            tfbss = el.get('TFBSs', 'None')
            tfbs_html = ""
            if tfbss and tfbss != "None":
                pills = [f"<span class='tfbs-pill'>{html.escape(t.strip())}</span>" for t in tfbss.split(',')]
                tfbs_html = f"<div class='tfbs-container'>{''.join(pills)}</div>"
            else:
                tfbs_html = "None"

            f.write(f"<tr>\n")
            f.write(f"<td><span class='ghid'>{html.escape(el['GHID'])}</span></td>\n")
            f.write(f"<td>{html.escape(el['GHtype'])}</td>\n")
            f.write(f"<td>{html.escape(str(el['Score']))}</td>\n")
            f.write(f"<td><span class='{elite_class}'>{html.escape(el['Elite'])}</span></td>\n")
            f.write(f"<td>{html.escape(el.get('Association', '-'))}</td>\n")
            f.write(f"<td>{location_html}</td>\n")
            f.write(f"<td>{external_links_html}</td>\n")
            f.write(f"<td>{tfbs_html}</td>\n")
            f.write(f"</tr>\n")
        
        f.write("</tbody>\n")
        f.write("</table>\n")
        f.write("</div>\n")
        f.write("</div>\n")
        f.write("</body>\n</html>\n")

def get_gene_info(gene_symbol, verbose=False):
    """
    Retrieves gene coordinates and metadata from Ensembl REST API.
    """
    server = "https://rest.ensembl.org"
    ext = f"/lookup/symbol/homo_sapiens/{gene_symbol}?expand=0"
    url = server + ext
    
    try:
        decoded = api_get(url, verbose=verbose)
        if not decoded:
            print(f"Warning: Could not find info for {gene_symbol}")
            return None
        
        # Extract name from description if possible
        # Description format: "carbonic anhydrase 10 [Source:HGNC Symbol;Acc:HGNC:1369]"
        description = decoded.get('description', '')
        gene_name = description.split(' [')[0] if ' [' in description else description
        
        return {
            'symbol': decoded['display_name'],
            'name': gene_name,
            'chrom': decoded['seq_region_name'],
            'start': decoded['start'],
            'end': decoded['end'],
            'strand': decoded['strand'],
            'raw': decoded
        }
    except Exception as e:
        print(f"Error fetching {gene_symbol} from Ensembl: {e}")
        return None

def get_tfbss(chrom, start, end, verbose=False):
    """
    Queries UCSC for Transcription Factor Binding Sites in a region.
    Returns list of dictionaries with name, chromStart, chromEnd.
    """
    if verbose:
        print(f"  Fetching TFBSs for {chrom}:{start}-{end}...")
    base_url = "https://api.genome.ucsc.edu/getData/track"
    url = f"{base_url}?genome=hg38;track=encRegTfbsClustered;chrom=chr{chrom};start={start};end={end}"
    
    data = api_get(url, verbose=verbose)
    if data:
        return data.get('encRegTfbsClustered', [])
    return []

def get_ensembl_regulatory_features(chrom, start, end, verbose=False):
    """
    Queries Ensembl for regulatory features in a region.
    Returns a list of dicts with id, start, end, type.
    """
    if verbose:
        print(f"  Fetching Ensembl regulatory features for {chrom}:{start}-{end}...")
    server = "https://rest.ensembl.org"
    url = f"{server}/overlap/region/homo_sapiens/{chrom}:{start}-{end}?feature=regulatory"
    
    data = api_get(url, verbose=verbose)
    return data or []

def get_epd_promoters(chrom, start, end, verbose=False):
    """
    Queries UCSC for EPDnew promoters in a region.
    """
    if verbose:
        print(f"  Fetching EPD promoters for {chrom}:{start}-{end}...")
    base_url = "https://api.genome.ucsc.edu/getData/track"
    url = f"{base_url}?genome=hg38;track=epdNewPromoter;chrom=chr{chrom};start={start};end={end}"
    
    data = api_get(url, verbose=verbose)
    if data:
        return data.get('epdNewPromoter', [])
    return []

def generate_gene_txt_report(gene_info, elements, output_file):
    """Generates a human-readable text report."""
    lines = []
    lines.append(f"Gene: {gene_info['symbol']} - {gene_info['name']}")
    lines.append(f"Location: chr{gene_info['chrom']}:{gene_info['start']}-{gene_info['end']}")
    lines.append(f"Found {len(elements)} GeneHancer elements:")
    lines.append("-" * 40)
    
    for el in elements:
        elite_star = "*" if el['Elite'] == "Elite" else " "
        lines.append(f"  [{el['GHID']}] {elite_star}{el['GHtype']:<18} | Score: {el['Score']:<4} | Elite: {el['Elite']}")
        lines.append(f"    Association: {el.get('Association', '-')}")
        lines.append(f"    Location:    {el['Location']}")
        lines.append(f"    Sources:     {el['Sources']}")
        lines.append(f"    External:    {el['External Links']}")
        lines.append(f"    TFBSs:       {el['TFBSs']}")
        lines.append("")
    
    report_content = "\n".join(lines)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report_content)
    return report_content

def fetch_regulatory_data(chrom, start, end, gene_symbol, window=50000, verbose=False):
    """
    Fetches all raw data required for a gene from various APIs.
    Returns a dictionary bundle of raw responses.
    """
    search_start = max(0, start - window)
    search_end = end + window
    
    if verbose:
        print(f"Querying regulatory data for {gene_symbol} in {window}bp window...")

    # 1. Ensembl Regulatory Features
    ensembl_features = get_ensembl_regulatory_features(chrom, search_start, search_end, verbose=verbose)
    
    # 2. EPD Promoters
    epd_promoters = get_epd_promoters(chrom, search_start, search_end, verbose=verbose)
    
    # 3. Window TFBSs
    window_tfbss = get_tfbss(chrom, search_start, search_end, verbose=verbose)
    
    # 4. GeneHancer Interactions
    if verbose:
        print(f"  Fetching GeneHancer interactions...")
    interactions_url = "https://api.genome.ucsc.edu/getData/track"
    url = f"{interactions_url}?genome=hg38;track=geneHancerInteractions;chrom=chr{chrom};start={search_start};end={search_end}"
    
    interactions_data = []
    idata = api_get(url, verbose=verbose)
    if idata:
        interactions_data = idata.get('geneHancerInteractions', [])

    # 5. GeneHancer Regulatory Elements
    if verbose:
        print(f"  Fetching GeneHancer elements...")
    url = f"{interactions_url}?genome=hg38;track=geneHancerRegElements;chrom=chr{chrom};start={search_start};end={search_end}"
    
    elements_data = []
    raw_api_response = api_get(url, verbose=verbose)
    if raw_api_response:
        elements_data = raw_api_response.get('geneHancerRegElements', [])

    return {
        'ensembl_reg': ensembl_features,
        'epd_promoters': epd_promoters,
        'window_tfbss': window_tfbss,
        'interactions': interactions_data,
        'genehancer_elements': elements_data,
        'raw_api_response': raw_api_response or {}
    }

def process_regulatory_data(raw_bundle, gene_symbol, gene_coords, locuszoom_id=None, filter_by_gene=False):
    """
    Processes a raw data bundle into the parsed elements list.
    Does NOT perform any API calls.
    """
    gene_start, gene_end = gene_coords
    
    # Map interactions for this gene
    target_ghids = {}
    interactions = raw_bundle.get('interactions', [])
    for item in interactions:
        if item.get('geneName') == gene_symbol:
            ghid = item.get('geneHancerIdentifier')
            method = item.get('geneAssociationMethods', 'Unknown')
            if ghid in target_ghids:
                if method not in target_ghids[ghid]:
                    target_ghids[ghid] += f", {method}"
            else:
                target_ghids[ghid] = method

    parsed_elements = []
    genehancer_elements = raw_bundle.get('genehancer_elements', [])
    if not genehancer_elements and 'raw_api_response' in raw_bundle:
        # Compatibility fallback for first version of bundle
        genehancer_elements = raw_bundle['raw_api_response'].get('geneHancerRegElements', [])

    for item in genehancer_elements:
        el_id = item.get('name')
        el_start = item.get('chromStart')
        el_end = item.get('chromEnd')
        
        # Filtering logic
        overlaps_gene = not (el_end < gene_start or el_start > gene_end)
        is_target = el_id in target_ghids
        
        if filter_by_gene:
            if not (is_target or overlaps_gene):
                continue

        # Determine association evidence
        if is_target:
            association_evidence = target_ghids[el_id]
        elif overlaps_gene and item.get('elementType') == 'Promoter':
            association_evidence = "Physical Overlap (TSS)"
        else:
            association_evidence = "-"

        # External Link overlap detection
        ext_urls = []
        for ens in raw_bundle.get('ensembl_reg', []):
            if not (ens['end'] < el_start or ens['start'] > el_end):
                ens_id = ens['id']
                url = f"https://www.ensembl.org/Homo_sapiens/Regulation/Summary?rf={ens_id}"
                ext_urls.append(f"[url={url}]{ens_id}[/url]")
        
        for epd in raw_bundle.get('epd_promoters', []):
            if not (epd['chromEnd'] < el_start or epd['chromStart'] > el_end):
                epd_id = epd['name']
                url = f"https://epd.expasy.org/epd/cgi-bin/get_doc?db=hgEpdNew&format=genome&entry={epd_id}"
                ext_urls.append(f"[url={url}]{epd_id}[/url]")
        
        # TFBS overlap detection
        tfbss_names = []
        window_tfbss = raw_bundle.get('window_tfbss', [])
        for tf in window_tfbss:
            if not (tf.get('chromEnd', 0) < el_start or tf.get('chromStart', 0) > el_end):
                if 'name' in tf:
                    tfbss_names.append(tf['name'])
        
        el_chrom = item.get('chrom')
        # Create BBCode URL
        clean_chrom = el_chrom.replace('chr', '')
        if locuszoom_id:
            bb_location = f"[url=https://my.locuszoom.org/gwas/{locuszoom_id}/region/?chrom={clean_chrom}&start={el_start}&end={el_end}]{el_chrom}:{el_start}-{el_end}[/url]"
        else:
            bb_location = f"{el_chrom}:{el_start}-{el_end}"

        parsed_elements.append({
            'Symbol': gene_symbol,
            'GHID': el_id,
            'GHtype': item.get('elementType', 'Unknown'),
            'Score': item.get('score', 0),
            'Elite': item.get('eliteness', '-'),
            'Association': association_evidence,
            'Sources': item.get('evidenceSources', ''),
            'External Links': ", ".join(ext_urls) if ext_urls else "None",
            'Location': bb_location,
            'TFBSs': ", ".join(tfbss_names) if tfbss_names else "None",
            'chrom': el_chrom,
            'start': el_start,
            'end': el_end
        })
    
    return parsed_elements

def main():
    parser = argparse.ArgumentParser(description="Fetch GeneHancer regulatory elements (promoters/enhancers) for genes.")
    parser.add_argument("-i", "--input", help="Path to a newline-separated file of gene symbols.")
    parser.add_argument("-o", "--output", help="Output CSV file path (default: gene_regulatory_elements_{genes}.csv).")
    parser.add_argument("-d", "--outdir", help="Output directory for all generated files.")
    parser.add_argument("-w", "--window", type=int, default=50000, help="Search window around gene in bp (default: 50000).")
    parser.add_argument("-r", "--raw", help="File to save raw API responses (default: raw_data_{genes}.json).")
    parser.add_argument("-a", "--all", action="store_true", help="Display all regulatory elements in terminal (default: show top 15).")
    parser.add_argument("-l", "--locuszoom", help="LocusZoom GWAS ID for location links.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging of API calls.")
    parser.add_argument("-f", "--filter", action="store_true", help="Only show elements that explicitly target the queried gene.")
    parser.add_argument("--html", action="store_true", help="Generate an HTML report for each gene.")
    parser.add_argument("--json-input", help="Process data from an existing raw JSON file instead of querying APIs.")
    parser.add_argument("genes", nargs="*", help="Optional gene symbols to process.")
    
    args = parser.parse_args()
    
    if args.outdir and not os.path.exists(args.outdir):
        os.makedirs(args.outdir)

    all_results = []
    raw_responses = {}
    genes_to_process = []

    if args.json_input:
        if not os.path.exists(args.json_input):
            print(f"Error: JSON input file '{args.json_input}' not found.")
            return
        with open(args.json_input, 'r') as f:
            raw_responses = json.load(f)
        genes_to_process = list(raw_responses.keys())
        print(f"Loaded data for {len(genes_to_process)} genes from JSON.")
    else:
        genes_list = []
        if args.input:
            if os.path.exists(args.input):
                with open(args.input, 'r') as f:
                    genes_list = [line.strip() for line in f if line.strip()]
            else:
                print(f"Error: Input file '{args.input}' not found.")
                return
        elif args.genes:
            genes_list = args.genes
        
        genes_to_process = genes_list

    if not genes_to_process:
        print("No genes to process.")
        return

    # Generate dynamic filenames
    gene_suffix = "_".join(genes_to_process[:3])
    if len(genes_to_process) > 3:
        gene_suffix += f"_plus_{len(genes_to_process)-3}_more"
    
    output_filename = args.output if args.output else f"gene_regulatory_elements_{gene_suffix}.csv"
    raw_filename = args.raw if args.raw else f"raw_data_{gene_suffix}.json"

    output_file = os.path.join(args.outdir, output_filename) if args.outdir else output_filename
    raw_file = os.path.join(args.outdir, raw_filename) if args.outdir else raw_filename

    print(f"Processing {len(genes_to_process)} genes...\n")

    for symbol in genes_to_process:
        if args.json_input:
            # Load from bundle
            gene_data = raw_responses.get(symbol)
            if not gene_data or 'gene_info' not in gene_data:
                print(f"Skipping {symbol} (Missing data in JSON).")
                continue
            
            loaded_info = gene_data['gene_info']
            # If it's the raw Ensembl format, convert it to our friendly format
            if 'display_name' in loaded_info and 'symbol' not in loaded_info:
                description = loaded_info.get('description', '')
                gene_name = description.split(' [')[0] if ' [' in description else description
                gene_info = {
                    'symbol': loaded_info['display_name'],
                    'name': gene_name,
                    'chrom': loaded_info['seq_region_name'],
                    'start': loaded_info['start'],
                    'end': loaded_info['end'],
                    'strand': loaded_info['strand'],
                    'raw': loaded_info
                }
            else:
                gene_info = loaded_info
            
            raw_bundle = gene_data
        else:
            # Fetch from API
            gene_info = get_gene_info(symbol, verbose=args.verbose)
            if not gene_info:
                print(f"Skipping {symbol} (Info not found).")
                continue
            
            raw_bundle = fetch_regulatory_data(
                gene_info['chrom'], 
                gene_info['start'], 
                gene_info['end'], 
                symbol, 
                window=args.window,
                verbose=args.verbose
            )
            raw_bundle['gene_info'] = gene_info
            raw_responses[symbol] = raw_bundle
            time.sleep(0.5)

        print(f"Gene: {gene_info['symbol']} - {gene_info['name']}")
        print(f"Location: chr{gene_info['chrom']}:{gene_info['start']}-{gene_info['end']}")
        
        elements = process_regulatory_data(
            raw_bundle, 
            symbol, 
            (gene_info['start'], gene_info['end']),
            locuszoom_id=args.locuszoom,
            filter_by_gene=args.filter
        )
        
        if elements:
            for el in elements:
                el['Name'] = gene_info['name']
            all_results.extend(elements)
            
            display_elements = sorted(elements, key=lambda x: (x['Elite'] == "Elite", x['Score']), reverse=True)
            
            gene_txt_file = f"{symbol}.txt"
            gene_txt_path = os.path.join(args.outdir, gene_txt_file) if args.outdir else gene_txt_file
            report_text = generate_gene_txt_report(gene_info, display_elements, gene_txt_path)
            
            limit = len(display_elements) if args.all else 15
            console_lines = report_text.split("\n")
            print("\n".join(console_lines[:limit * 6 + 3]))
            
            if not args.all and len(display_elements) > 15:
                print(f"  ... and {len(display_elements)-15} more (full list in {gene_txt_path}).")
            print("-" * 40)

            if args.html:
                gene_html_file = f"{symbol}.html"
                gene_html_path = os.path.join(args.outdir, gene_html_file) if args.outdir else gene_html_file
                generate_gene_html_report(gene_info, display_elements, gene_html_path, locuszoom_id=args.locuszoom)
                print(f"  -> HTML report saved to {gene_html_path}")
            
            # Save individual CSV for each gene
            gene_csv_file = f"gene_regulatory_elements_{symbol}.csv"
            gene_csv_path = os.path.join(args.outdir, gene_csv_file) if args.outdir else gene_csv_file
            pd.DataFrame(elements).to_csv(gene_csv_path, index=False)
            print(f"  -> Data saved to {gene_csv_path}")
        else:
            print("  -> No elements found.")

    # Save raw responses (only if we didn't just read them)
    if not args.json_input:
        with open(raw_file, 'w') as f:
            json.dump(raw_responses, f, indent=2)
        print(f"\nSaved raw API responses to '{raw_file}'")

    if all_results:
        df = pd.DataFrame(all_results)
        cols = ['Symbol', 'Name', 'GHID', 'GHtype', 'Score', 'Elite', 'Association', 'Location', 'Sources', 'External Links', 'TFBSs']
        df = df[cols]
        df_sorted = df.sort_values(by=['Symbol', 'Elite', 'Score'], ascending=[True, False, False])
        df_sorted.to_csv(output_file, index=False)
        print(f"Saved complete results to '{output_file}'")
    else:
        print("\nNo regulatory elements found.")

if __name__ == "__main__":
    main()
