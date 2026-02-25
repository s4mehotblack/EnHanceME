import os
import pandas as pd
import argparse
from ui_core import ReportEngine

def main():
    parser = argparse.ArgumentParser(description="Analyze shared GeneHancer elements across multiple gene results.")
    parser.add_argument("-d", "--dir", required=True, help="Directory containing gene_regulatory_elements_*.csv files.")
    parser.add_argument("-o", "--output", default="shared_elements_report.html", help="Output HTML report file.")
    parser.add_argument("-l", "--locuszoom", help="LocusZoom GWAS ID for location links.")
    args = parser.parse_args()

    if not os.path.exists(args.dir):
        print(f"Error: Directory {args.dir} not found.")
        return

    csv_files = [f for f in os.listdir(args.dir) if f.startswith('gene_regulatory_elements_') and f.endswith('.csv')]
    if not csv_files:
        print("No regulatory element CSV files found.")
        return

    print(f"Processing {len(csv_files)} files...")
    all_data = []
    for f in csv_files:
        try:
            df = pd.read_csv(os.path.join(args.dir, f))
            if not df.empty: all_data.append(df)
        except Exception as e: print(f"Error reading {f}: {e}")

    if not all_data:
        print("No data could be loaded.")
        return

    combined_df = pd.concat(all_data, ignore_index=True)
    
    # Aggregation for shared view
    shared_agg = combined_df.groupby('GHID').agg({
        'Symbol': lambda x: ", ".join(sorted(list(set(x)))), # Store as CSV string for ReportEngine to handle
        'GHtype': 'first',
        'Score': 'max',
        'Elite': 'first',
        'Location': 'first',
        'External Links': 'first',
        'TFBSs': 'first'
    }).reset_index()
    
    # Count unique genes per GHID
    shared_agg['GeneCount'] = combined_df.groupby('GHID')['Symbol'].nunique().values
    
    # Filter for shared hotspots
    shared_elements = shared_agg[shared_agg['GeneCount'] >= 2].copy()
    shared_elements = shared_elements.sort_values(by=['GeneCount', 'Score'], ascending=[False, False])
    
    summary_stats = {
        "Total Unique Elements": len(shared_agg),
        "Shared Hotspots (>=2 genes)": len(shared_elements)
    }

    # For the shared report, we'll map 'Symbol' to 'Targeted Genes' label
    shared_elements = shared_elements.rename(columns={'Symbol': 'Targeted Genes'})
    
    ReportEngine.generate_report(
        shared_elements,
        "Shared GeneHancer Hotspots",
        summary_stats,
        args.output,
        locuszoom_id=args.locuszoom
    )
    print(f"\nReport generated: {args.output}")

if __name__ == "__main__":
    main()
