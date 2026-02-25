import os
import pandas as pd
import argparse
from ui_core import ReportEngine

def refresh_directory(directory, locuszoom_id=None):
    if not os.path.exists(directory):
        print(f"Error: Directory {directory} not found.")
        return

    csv_files = [f for f in os.listdir(directory) if f.startswith('gene_regulatory_elements_') and f.endswith('.csv') and "_plus_" not in f]
    
    if not csv_files:
        print("No individual gene CSV files found to refresh.")
        return

    print(f"Refreshing UI for {len(csv_files)} genes in '{directory}'...")
    
    for filename in csv_files:
        path = os.path.join(directory, filename)
        try:
            df = pd.read_csv(path)
            if df.empty:
                continue
            
            symbol = str(df['Symbol'].iloc[0])
            name = str(df['Name'].iloc[0]) if 'Name' in df.columns else symbol
            output_html = os.path.join(directory, f"{symbol}.html")
            
            # If the CSV has GWAS columns, the engine will handle them automatically
            ReportEngine.generate_report(
                df,
                f"Regulatory Elements: {symbol}",
                {"Gene": name},
                output_html,
                locuszoom_id=locuszoom_id
            )
            print(f"  Refreshed: {symbol}.html")
            
        except Exception as e:
            print(f"  Error refreshing {filename}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Regenerate HTML reports from existing CSV data.")
    parser.add_argument("-d", "--dir", required=True, help="Directory containing your .csv results.")
    parser.add_argument("-l", "--locuszoom", help="LocusZoom GWAS ID for location links.")
    args = parser.parse_args()
    
    refresh_directory(args.dir, args.locuszoom)
    
    # Automatically sync the TF dashboard
    print("\nSyncing TF Dashboard...")
    try:
        from make_tf_index import generate_index_data, write_dashboard_html
        import json
        
        gene_index = generate_index_data(args.dir)
        js_path = os.path.join(args.dir, "index_data.js")
        with open(js_path, 'w', encoding='utf-8') as f:
            f.write("const GENE_INDEX = ")
            json.dump(gene_index, f, indent=2)
            f.write(";")
        
        html_path = os.path.join(args.dir, "dashboard.html")
        write_dashboard_html(html_path, "Mechanism Explorer")
        print(f"  Dashboard Updated: {html_path}")
    except Exception as e:
        print(f"  Warning: Failed to update TF dashboard: {e}")

    print("\nUI Refresh Complete.")

if __name__ == "__main__":
    main()
