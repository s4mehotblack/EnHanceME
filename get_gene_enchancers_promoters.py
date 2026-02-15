import requests
import pandas as pd
import time
import argparse
import os
import json

def get_gene_info(gene_symbol):
    """
    Retrieves gene coordinates and metadata from Ensembl REST API.
    """
    server = "https://rest.ensembl.org"
    ext = f"/lookup/symbol/homo_sapiens/{gene_symbol}?expand=0"
    
    try:
        r = requests.get(server + ext, headers={"Content-Type": "application/json"})
        if not r.ok:
            print(f"Warning: Could not find info for {gene_symbol}")
            return None
        
        decoded = r.json()
        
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

def get_tfbss(chrom, start, end):
    """
    Queries UCSC for Transcription Factor Binding Sites in a region.
    """
    base_url = "https://api.genome.ucsc.edu/getData/track"
    params = {
        "genome": "hg38",
        "track": "encRegTfbsClustered",
        "chrom": f"chr{chrom}",
        "start": start,
        "end": end
    }
    try:
        r = requests.get(base_url, params=params)
        data = r.json()
        track_data = data.get('encRegTfbsClustered', [])
        return [item['name'] for item in track_data if 'name' in item]
    except:
        return []

def get_ensembl_regulatory_features(chrom, start, end):
    """
    Queries Ensembl for regulatory features in a region.
    Returns a list of dicts with id, start, end, type.
    """
    server = "https://rest.ensembl.org"
    ext = f"/overlap/region/homo_sapiens/{chrom}:{start}-{end}?feature=regulatory"
    try:
        r = requests.get(server + ext, headers={"Content-Type": "application/json"})
        if r.ok:
            return r.json()
        return []
    except:
        return []

def get_epd_promoters(chrom, start, end):
    """
    Queries UCSC for EPDnew promoters in a region.
    """
    base_url = "https://api.genome.ucsc.edu/getData/track"
    params = {
        "genome": "hg38",
        "track": "epdNewPromoter",
        "chrom": f"chr{chrom}",
        "start": start,
        "end": end
    }
    try:
        r = requests.get(base_url, params=params)
        data = r.json()
        return data.get('epdNewPromoter', [])
    except:
        return []

def get_regulatory_elements(chrom, start, end, gene_symbol, window=50000):
    """
    Queries UCSC Genome Browser API for the specific 'geneHancerRegElements' track.
    """
    search_start = max(0, start - window)
    search_end = end + window
    
    # Pre-fetch external data for the entire window
    ensembl_features = get_ensembl_regulatory_features(chrom, search_start, search_end)
    epd_promoters = get_epd_promoters(chrom, search_start, search_end)
    
    base_url = "https://api.genome.ucsc.edu/getData/track"
    params = {
        "genome": "hg38",
        "track": "geneHancerRegElements",
        "chrom": f"chr{chrom}", 
        "start": search_start,
        "end": search_end
    }
    
    try:
        r = requests.get(base_url, params=params)
        data = r.json()
        
        if 'error' in data:
            print(f"  API Error for {gene_symbol}: {data['error']}")
            return [], data

        track_data = data.get('geneHancerRegElements', [])
        parsed_elements = []
        
        for item in track_data:
            el_chrom = item.get('chrom')
            el_start = item.get('chromStart')
            el_end = item.get('chromEnd')
            el_id = item.get('name')
            el_score = item.get('score', 0)
            el_type = item.get('elementType', 'Unknown')
            el_sources = item.get('evidenceSources', '')
            el_elite = item.get('eliteness', '-')
            
            # Create BBCode URL for Location
            clean_chrom = el_chrom.replace('chr', '')
            bb_location = f"[url=https://my.locuszoom.org/gwas/894183/region/?chrom={clean_chrom}&start={el_start}&end={el_end}]{el_chrom}:{el_start}-{el_end}[/url]"
            
            # Find overlapping external features
            ext_urls = []
            
            # Ensembl overlaps
            for ens in ensembl_features:
                if not (ens['end'] < el_start or ens['start'] > el_end):
                    ens_id = ens['id']
                    url = f"https://www.ensembl.org/Homo_sapiens/Regulation/Summary?rf={ens_id}"
                    ext_urls.append(f"[url={url}]{ens_id}[/url]")
            
            # EPD overlaps
            for epd in epd_promoters:
                if not (epd['chromEnd'] < el_start or epd['chromStart'] > el_end):
                    epd_id = epd['name']
                    # Using the working expasy.org domain as requested
                    url = f"https://epd.expasy.org/epd/cgi-bin/get_doc?db=hgEpdNew&format=genome&entry={epd_id}"
                    ext_urls.append(f"[url={url}]{epd_id}[/url]")
            
            external_links = ", ".join(ext_urls) if ext_urls else "None"
            
            # Fetch TFBSs for this element
            tfbss = get_tfbss(chrom, el_start, el_end)
            
            parsed_elements.append({
                'Symbol': gene_symbol,
                'GHID': el_id,
                'GHtype': el_type,
                'Score': el_score,
                'Elite': el_elite,
                'Sources': el_sources,
                'External Links': external_links,
                'Location': bb_location,
                'TFBSs': ", ".join(tfbss) if tfbss else "None",
                'chrom': el_chrom,
                'start': el_start,
                'end': el_end
            })
            
        return parsed_elements, data
        
    except Exception as e:
        print(f"Error querying UCSC for {gene_symbol}: {e}")
        return [], None

def main():
    parser = argparse.ArgumentParser(description="Fetch GeneHancer regulatory elements (promoters/enhancers) for genes.")
    parser.add_argument("-i", "--input", help="Path to a newline-separated file of gene symbols.")
    parser.add_argument("-o", "--output", help="Output CSV file path (default: gene_regulatory_elements_{genes}.csv).")
    parser.add_argument("-d", "--outdir", help="Output directory for all generated files.")
    parser.add_argument("-w", "--window", type=int, default=50000, help="Search window around gene in bp (default: 50000).")
    parser.add_argument("-r", "--raw", help="File to save raw API responses (default: raw_data_{genes}.json).")
    parser.add_argument("-a", "--all", action="store_true", help="Display all regulatory elements in terminal (default: show top 15).")
    parser.add_argument("genes", nargs="*", help="Optional gene symbols to process.")
    
    args = parser.parse_args()
    
    if args.outdir and not os.path.exists(args.outdir):
        os.makedirs(args.outdir)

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
    else:
        genes_list = ["CA10", "OR5V1"]

    if not genes_list:
        print("No genes provided to process.")
        return

    # Generate dynamic filenames based on genes
    gene_suffix = "_".join(genes_list[:3])
    if len(genes_list) > 3:
        gene_suffix += f"_plus_{len(genes_list)-3}_more"
    
    output_filename = args.output if args.output else f"gene_regulatory_elements_{gene_suffix}.csv"
    raw_filename = args.raw if args.raw else f"raw_data_{gene_suffix}.json"

    if args.outdir:
        output_file = os.path.join(args.outdir, output_filename)
        raw_file = os.path.join(args.outdir, raw_filename)
    else:
        output_file = output_filename
        raw_file = raw_filename

    all_results = []
    raw_responses = {}

    print(f"Processing {len(genes_list)} genes...\n")

    for symbol in genes_list:
        gene_info = get_gene_info(symbol)
        if not gene_info:
            print(f"Skipping {symbol} (Info not found).")
            continue
            
        print(f"Gene: {gene_info['symbol']} - {gene_info['name']}")
        print(f"Location: chr{gene_info['chrom']}:{gene_info['start']}-{gene_info['end']}")
        
        elements, raw_ucsc = get_regulatory_elements(gene_info['chrom'], gene_info['start'], gene_info['end'], symbol, window=args.window)
        
        # Store raw data
        raw_responses[symbol] = {
            'ensembl': gene_info['raw'],
            'ucsc_genehancer': raw_ucsc
        }
        
        if elements:
            # Add Gene Name to each element for the final CSV
            for el in elements:
                el['Name'] = gene_info['name']
            
            all_results.extend(elements)
            
            # Human readable display
            print(f"Found {len(elements)} GeneHancer elements:")
            
            # Sort by Elite status (Elite first) and then Score (Descending)
            # True sorts after False, so (is_elite, score) with reverse=True puts Elite/High Score at top
            display_elements = sorted(
                elements, 
                key=lambda x: (x['Elite'] == "Elite", x['Score']), 
                reverse=True
            )
            
            # Use limit unless --all is specified
            limit = len(display_elements) if args.all else 15
            
            for el in display_elements[:limit]:
                elite_star = "*" if el['Elite'] == "Elite" else " "
                print(f"  [{el['GHID']}] {elite_star}{el['GHtype']:<18} | Score: {el['Score']:<4} | {el['Location']}")
                print(f"    Sources:  {el['Sources']}")
                print(f"    External: {el['External Links']}")
                print(f"    TFBSs:    {el['TFBSs']}")
            
            if not args.all and len(display_elements) > 15:
                print(f"  ... and {len(display_elements)-15} more.")
            print("-" * 40)
        else:
            print("  -> No elements found.")
            
        time.sleep(0.5)

    # Save raw responses
    with open(raw_file, 'w') as f:
        json.dump(raw_responses, f, indent=2)
    print(f"\nSaved raw API responses to '{raw_file}'")

    if all_results:
        df = pd.DataFrame(all_results)
        # Reorder columns for CSV
        cols = ['Symbol', 'Name', 'GHID', 'GHtype', 'Score', 'Elite', 'Location', 'Sources', 'External Links', 'TFBSs']
        df = df[cols]
        
        # Sort CSV: Symbol (A-Z), Elite (Descending puts 'Elite' before '-'), Score (Descending)
        df_sorted = df.sort_values(
            by=['Symbol', 'Elite', 'Score'], 
            ascending=[True, False, False]
        )
        
        df_sorted.to_csv(output_file, index=False)
        print(f"Saved complete results to '{output_file}'")
    else:
        print("\nNo regulatory elements found.")

if __name__ == "__main__":
    main()
