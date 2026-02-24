import os
import re
import csv
import argparse
from collections import defaultdict
from ui_core import ReportEngine

def main():
    parser = argparse.ArgumentParser(description="Analyze gene interactions in regulatory elements.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-i", "--input", help="Path to candidate genes file.")
    group.add_argument("-g", "--gene", help="Single gene symbol to analyze.")
    parser.add_argument("-d", "--dir", required=True, help="Directory containing regulatory element CSV files.")
    parser.add_argument("-o", "--output", help="Output report file path.")
    parser.add_argument("--expand", action="store_true", help="Output details of promoters/enhancers for each match.")
    parser.add_argument("--all-columns", action="store_true", help="Search all CSV columns (mimics grep).")
    parser.add_argument("--html", action="store_true", help="Generate an HTML report.")
    parser.add_argument("-l", "--locuszoom", help="LocusZoom GWAS ID for location links.")
    args = parser.parse_args()

    if not os.path.exists(args.dir):
        print(f"Error: Search directory {args.dir} not found.")
        return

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
    
    output_file = args.output or f"{prefix}_binding_report.{('html' if args.html else 'txt')}"
    print(f"Loaded {len(candidates)} candidate genes.")

    results = {gene: [] for gene in candidates}
    csv_files = [f for f in os.listdir(args.dir) if f.endswith('.csv') and f.startswith('gene_regulatory_elements_')]
    search_mode = "All Columns" if args.all_columns else "TFBSs Column Only"
    print(f"Analyzing {len(csv_files)} files... (Mode: {search_mode})")

    for filename in csv_files:
        # Extract target gene name from filename like gene_regulatory_elements_SOX6.csv
        target_gene = filename.replace('gene_regulatory_elements_', '').replace('.csv', '')
        file_path = os.path.join(args.dir, filename)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    search_content = " ".join(row.values()) if args.all_columns else row.get('TFBSs', '')
                    for candidate in candidates:
                        if candidate == target_gene: continue
                        if candidate in str(search_content):
                            if args.expand or args.html:
                                # Standardize keys for ReportEngine
                                results[candidate].append({
                                    'Symbol': candidate,
                                    'Target': target_gene, # Special column for interaction report
                                    'GHID': row.get('GHID', 'N/A'),
                                    'GHtype': row.get('GHtype', 'N/A'),
                                    'Score': row.get('Score', 'N/A'),
                                    'Elite': row.get('Elite', 'N/A'),
                                    'Location': row.get('Location', 'N/A'),
                                    'External Links': row.get('External Links', 'N/A'),
                                    'TFBSs': row.get('TFBSs', 'N/A'),
                                    'Association': row.get('Association', '-')
                                })
                            else:
                                if target_gene not in results[candidate]:
                                    results[candidate].append(target_gene)
        except Exception as e:
            print(f"Error reading {filename}: {e}")

    if args.html:
        # For interaction reports, we combine all candidate results
        all_flattened = []
        for cand, matches in results.items():
            for m in matches:
                # Add 'Symbol' so the engine shows which candidate gene is binding
                m['Symbol'] = cand
                all_flattened.append(m)
        
        ReportEngine.generate_report(
            all_flattened, 
            "Gene Interaction Report", 
            {"Search Mode": search_mode, "Source Dir": args.dir}, 
            output_file, 
            locuszoom_id=args.locuszoom
        )
    else:
        # Text report logic
        report_lines = ["--- Gene Binding Site Report ---", f"Search Mode: {search_mode}", "Format: Binding Gene -> Matches\n"]
        found_any = False
        for gene in sorted(candidates):
            matches = results[gene]
            if matches:
                found_any = True
                if args.expand:
                    report_lines.append(f"== {gene} ==")
                    grouped = defaultdict(list)
                    for m in matches: grouped[m['Target']].append(m)
                    for target, elements in sorted(grouped.items()):
                        report_lines.append(f"  Target: {target}")
                        for el in elements:
                            report_lines.append(f"    - {el['GHID']} ({el['GHtype']}) | Score: {el['Score']} | Elite: {el['Elite']}")
                            report_lines.append(f"      Location: {el['Location']}")
                    report_lines.append("")
                else:
                    report_lines.append(f"{gene}: found in {len(matches)} other genes: {', '.join(sorted(matches))}")
        if not found_any: report_lines.append("No matches found.")
        with open(output_file, 'w') as f: f.write("\n".join(report_lines))

    print(f"\nReport saved to {output_file}")

if __name__ == "__main__":
    main()
