import urllib.request
import pandas as pd
import time
import argparse
import os
import json
import re
import html
from datetime import datetime
from ui_core import ReportEngine

def api_get(url, headers=None, verbose=False):
    """Lighter wrapper for API calls using urllib to avoid 'requests' library stalls."""
    req_headers = headers or {}
    if "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "application/json"
    
    try:
        req = urllib.request.Request(url, headers=req_headers)
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            print(f"\n[!!!] TIMEOUT ERROR: The request to {url} timed out after 60 seconds.")
        elif verbose:
            print(f"    API Call failed: {url} - Error: {e}")
        return None
    except Exception as e:
        if verbose:
            print(f"    Unexpected error in API Call: {url} - Error: {e}")
        return None

def get_gene_info(gene_symbol, verbose=False):
    """Retrieves gene coordinates and metadata from Ensembl REST API."""
    url = f"https://rest.ensembl.org/lookup/symbol/homo_sapiens/{gene_symbol}?expand=0"
    try:
        decoded = api_get(url, verbose=verbose)
        if not decoded: return None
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
        print(f"Error fetching {gene_symbol}: {e}")
        return None

def get_tfbss(chrom, start, end, verbose=False):
    url = f"https://api.genome.ucsc.edu/getData/track?genome=hg38;track=encRegTfbsClustered;chrom=chr{chrom};start={start};end={end}"
    data = api_get(url, verbose=verbose)
    return data.get('encRegTfbsClustered', []) if data else []

def get_ensembl_regulatory_features(chrom, start, end, verbose=False):
    url = f"https://rest.ensembl.org/overlap/region/homo_sapiens/{chrom}:{start}-{end}?feature=regulatory"
    return api_get(url, verbose=verbose) or []

def get_epd_promoters(chrom, start, end, verbose=False):
    url = f"https://api.genome.ucsc.edu/getData/track?genome=hg38;track=epdNewPromoter;chrom=chr{chrom};start={start};end={end}"
    data = api_get(url, verbose=verbose)
    return data.get('epdNewPromoter', []) if data else []

def generate_gene_txt_report(gene_info, elements, output_file):
    """Generates a human-readable text report."""
    lines = [f"Gene: {gene_info['symbol']} - {gene_info['name']}", f"Location: chr{gene_info['chrom']}:{gene_info['start']}-{gene_info['end']}", f"Found {len(elements)} GeneHancer elements:", "-" * 40]
    for el in elements:
        elite_star = "*" if el['Elite'] == "Elite" else " "
        lines.append(f"  [{el['GHID']}] {elite_star}{el['GHtype']:<18} | Score: {el['Score']:<4} | Elite: {el['Elite']}")
        lines.append(f"    Association: {el.get('Association', '-')}")
        lines.append(f"    Location:    {el['Location']}")
        lines.append(f"    Sources:     {el['Sources']}")
        lines.append(f"    External:    {el['External Links']}")
        lines.append(f"    TFBSs:       {el['TFBSs']}\n")
    report_content = "\n".join(lines)
    with open(output_file, 'w', encoding='utf-8') as f: f.write(report_content)
    return report_content

def fetch_regulatory_data(chrom, start, end, gene_symbol, window=50000, verbose=False):
    search_start = max(0, start - window)
    search_end = end + window
    if verbose: print(f"Querying regulatory data for {gene_symbol} in {window}bp window...")
    
    res = {
        'ensembl_reg': get_ensembl_regulatory_features(chrom, search_start, search_end, verbose=verbose),
        'epd_promoters': get_epd_promoters(chrom, search_start, search_end, verbose=verbose),
        'window_tfbss': get_tfbss(chrom, search_start, search_end, verbose=verbose)
    }
    
    base_url = "https://api.genome.ucsc.edu/getData/track"
    i_url = f"{base_url}?genome=hg38;track=geneHancerInteractions;chrom=chr{chrom};start={search_start};end={search_end}"
    idata = api_get(i_url, verbose=verbose)
    res['interactions'] = idata.get('geneHancerInteractions', []) if idata else []

    e_url = f"{base_url}?genome=hg38;track=geneHancerRegElements;chrom=chr{chrom};start={search_start};end={search_end}"
    edata = api_get(e_url, verbose=verbose)
    res['genehancer_elements'] = edata.get('geneHancerRegElements', []) if edata else []
    res['raw_api_response'] = edata or {}
    return res

def process_regulatory_data(raw_bundle, gene_symbol, gene_coords, locuszoom_id=None, filter_by_gene=False):
    gene_start, gene_end = gene_coords
    target_ghids = {}
    for item in raw_bundle.get('interactions', []):
        if item.get('geneName') == gene_symbol:
            ghid = item.get('geneHancerIdentifier')
            method = item.get('geneAssociationMethods', 'Unknown')
            target_ghids[ghid] = target_ghids.get(ghid, "") + (", " if ghid in target_ghids else "") + method

    parsed_elements = []
    elements = raw_bundle.get('genehancer_elements', [])
    if not elements and 'raw_api_response' in raw_bundle:
        elements = raw_bundle['raw_api_response'].get('geneHancerRegElements', [])

    for item in elements:
        el_id, el_start, el_end = item.get('name'), item.get('chromStart'), item.get('chromEnd')
        overlaps = not (el_end < gene_start or el_start > gene_end)
        is_target = el_id in target_ghids
        if filter_by_gene and not (is_target or overlaps): continue

        evidence = target_ghids[el_id] if is_target else ("Physical Overlap (TSS)" if overlaps and item.get('elementType') == 'Promoter' else "-")
        
        ext_urls = []
        for ens in raw_bundle.get('ensembl_reg', []):
            if not (ens['end'] < el_start or ens['start'] > el_end):
                ext_urls.append(f"[url=https://www.ensembl.org/Homo_sapiens/Regulation/Summary?rf={ens['id']}]{ens['id']}[/url]")
        for epd in raw_bundle.get('epd_promoters', []):
            if not (epd['chromEnd'] < el_start or epd['chromStart'] > el_end):
                ext_urls.append(f"[url=https://epd.expasy.org/epd/cgi-bin/get_doc?db=hgEpdNew&format=genome&entry={epd['name']}]{epd['name']}[/url]")
        
        tfbss = [tf['name'] for tf in raw_bundle.get('window_tfbss', []) if not (tf.get('chromEnd', 0) < el_start or tf.get('chromStart', 0) > el_end) and 'name' in tf]
        
        chrom = item.get('chrom')
        clean_c = chrom.replace('chr', '')
        loc = f"[url=https://my.locuszoom.org/gwas/{locuszoom_id}/region/?chrom={clean_c}&start={el_start}&end={el_end}]{chrom}:{el_start}-{el_end}[/url]" if locuszoom_id else f"{chrom}:{el_start}-{el_end}"

        parsed_elements.append({
            'Symbol': gene_symbol, 'GHID': el_id, 'GHtype': item.get('elementType', 'Unknown'),
            'Score': item.get('score', 0), 'Elite': item.get('eliteness', '-'), 'Association': evidence,
            'Sources': item.get('evidenceSources', ''), 'External Links': ", ".join(ext_urls) if ext_urls else "None",
            'Location': loc, 'TFBSs': ", ".join(tfbss) if tfbss else "None",
            'chrom': chrom, 'start': el_start, 'end': el_end
        })
    return parsed_elements

def main():
    parser = argparse.ArgumentParser(description="Fetch GeneHancer regulatory elements.")
    parser.add_argument("-i", "--input", help="Path to gene list.")
    parser.add_argument("-o", "--output", help="Output CSV name.")
    parser.add_argument("-d", "--outdir", help="Output directory.")
    parser.add_argument("-w", "--window", type=int, default=50000)
    parser.add_argument("-r", "--raw", help="Raw JSON name.")
    parser.add_argument("-a", "--all", action="store_true")
    parser.add_argument("-l", "--locuszoom")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("-f", "--filter", action="store_true")
    parser.add_argument("--html", action="store_true")
    parser.add_argument("--json-input")
    parser.add_argument("genes", nargs="*")
    args = parser.parse_args()

    if args.outdir and not os.path.exists(args.outdir): os.makedirs(args.outdir)

    all_results, raw_responses, genes_to_process = [], {}, []
    if args.json_input:
        with open(args.json_input, 'r') as f: raw_responses = json.load(f)
        genes_to_process = list(raw_responses.keys())
    else:
        if args.input:
            with open(args.input, 'r') as f: genes_to_process = [l.strip() for l in f if l.strip()]
        else: genes_to_process = args.genes

    if not genes_to_process: return

    for symbol in genes_to_process:
        if args.json_input:
            gene_data = raw_responses.get(symbol)
            if not gene_data or 'gene_info' not in gene_data: continue
            l_info = gene_data['gene_info']
            if 'display_name' in l_info and 'symbol' not in l_info:
                desc = l_info.get('description', '')
                gene_info = {'symbol': l_info['display_name'], 'name': desc.split(' [')[0] if ' [' in desc else desc, 'chrom': l_info['seq_region_name'], 'start': l_info['start'], 'end': l_info['end'], 'strand': l_info['strand'], 'raw': l_info}
            else: gene_info = l_info
            raw_bundle = gene_data
        else:
            gene_info = get_gene_info(symbol, verbose=args.verbose)
            if not gene_info: continue
            raw_bundle = fetch_regulatory_data(gene_info['chrom'], gene_info['start'], gene_info['end'], symbol, window=args.window, verbose=args.verbose)
            raw_bundle['gene_info'] = gene_info
            raw_responses[symbol] = raw_bundle
            time.sleep(0.5)

        print(f"Gene: {gene_info['symbol']} - {gene_info['name']}")
        elements = process_regulatory_data(raw_bundle, symbol, (gene_info['start'], gene_info['end']), locuszoom_id=args.locuszoom, filter_by_gene=args.filter)
        
        if elements:
            for el in elements: el['Name'] = gene_info['name']
            all_results.extend(elements)
            display = sorted(elements, key=lambda x: (x['Elite'] == "Elite", x['Score']), reverse=True)
            
            # Paths for this gene's individual files
            txt_p = os.path.join(args.outdir, f"{symbol}.txt") if args.outdir else f"{symbol}.txt"
            csv_p = os.path.join(args.outdir, f"gene_regulatory_elements_{symbol}.csv") if args.outdir else f"gene_regulatory_elements_{symbol}.csv"
            json_p = os.path.join(args.outdir, f"raw_data_{symbol}.json") if args.outdir else f"raw_data_{symbol}.json"
            
            # 1. Save Text Report
            rep_t = generate_gene_txt_report(gene_info, display, txt_p)
            print("\n".join(rep_t.split("\n")[:93])) # show top 15ish
            
            # 2. Save CSV Data (needed for annotation)
            pd.DataFrame(elements).to_csv(csv_p, index=False)
            
            # 3. Save JSON Bundle (needed for offline reprocessing)
            with open(json_p, 'w') as f:
                json.dump({symbol: raw_bundle}, f, indent=2)

            # 4. Save HTML Report
            if args.html:
                html_p = os.path.join(args.outdir, f"{symbol}.html") if args.outdir else f"{symbol}.html"
                ReportEngine.generate_report(display, f"Regulatory Elements for {symbol}", {"Full Name": gene_info['name'], "Location": f"chr{gene_info['chrom']}:{gene_info['start']}-{gene_info['end']}"}, html_p, locuszoom_id=args.locuszoom)
        else: print("  -> No elements found.")

    # Save consolidated raw response if not in offline mode
    if not args.json_input:
        default_raw = f"raw_data_batch.json"
        raw_p = os.path.join(args.outdir, args.raw or default_raw) if args.outdir else (args.raw or default_raw)
        with open(raw_p, 'w') as f: json.dump(raw_responses, f, indent=2)

    if all_results:
        df = pd.DataFrame(all_results)
        cols = ['Symbol', 'Name', 'GHID', 'GHtype', 'Score', 'Elite', 'Association', 'Location', 'Sources', 'External Links', 'TFBSs']
        df = df[[c for c in cols if c in df.columns]]
        
        default_csv = "results.csv"
        csv_out_p = os.path.join(args.outdir, args.output or default_csv) if args.outdir else (args.output or default_csv)
        
        df.sort_values(by=['Symbol', 'Elite', 'Score'], ascending=[True, False, False]).to_csv(csv_out_p, index=False)
        print(f"\nConsolidated results saved to {csv_out_p}")

if __name__ == "__main__": main()
