import os
import pandas as pd
import argparse
from collections import Counter

def report_stats(directory, search_terms=None, top_n=30):
    if not os.path.isdir(directory):
        print(f"Error: {directory} is not a directory.")
        return

    # Find individual gene CSVs (ignore consolidated files)
    csv_files = [f for f in os.listdir(directory) 
                 if f.startswith('gene_regulatory_elements_') 
                 and f.endswith('.csv') 
                 and "_plus_" not in f 
                 and f != "results.csv"]
    
    if not csv_files:
        print(f"No individual gene CSV files found in {directory}")
        return

    all_tfs = []
    total_elements = 0
    
    print(f"Analyzing {len(csv_files)} individual gene files in {directory}...")

    for filename in csv_files:
        file_path = os.path.join(directory, filename)
        try:
            df = pd.read_csv(file_path)
            if df.empty or 'TFBSs' not in df.columns:
                continue
            
            total_elements += len(df)
            
            # Extract all TFs from the TFBSs column
            for tfbs_str in df['TFBSs'].dropna():
                if str(tfbs_str).lower() in ['none', '-']:
                    continue
                # Split by comma and clean whitespace
                tfs = [t.strip() for t in str(tfbs_str).split(',') if t.strip()]
                all_tfs.extend(tfs)
                
        except Exception as e:
            print(f"  Warning: Could not read {filename}: {e}")

    if total_elements == 0:
        print("No regulatory elements found to analyze.")
        return

    # Count occurrences
    tf_counts = Counter(all_tfs)
    
    print("\n" + "="*50)
    print(" REGULATORY ELEMENT TF PROFILE")
    print("="*50)
    print(f"{'Total Genes Processed':<30}: {len(csv_files)}")
    print(f"{'Total Promoters/Enhancers':<30}: {total_elements}")
    print(f"{'Unique TFs Discovered':<30}: {len(tf_counts)}")
    print("-" * 50)

    # 1. If specific search terms were provided, report on those
    if search_terms:
        print(f"\nTargeted Term Profile:")
        for term in search_terms:
            # Match term as a substring in the unique TFs found
            count = sum(count for tf, count in tf_counts.items() if term.lower() in tf.lower())
            percentage = (count / total_elements * 100)
            print(f"  {term:<15}: {count:<8} ({percentage:>6.2f}% of elements)")
        print("-" * 50)

    # 2. Always show the top N discovered TFs
    print(f"\nTop {top_n} Most Frequent TFs:")
    for tf, count in tf_counts.most_common(top_n):
        percentage = (count / total_elements * 100)
        print(f"  {tf:<15}: {count:<8} ({percentage:>6.2f}%)")
    print("="*50 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Audit Transcription Factor profiles across GeneHancer results.")
    parser.add_argument("directory", help="Directory containing individual gene CSV files.")
    parser.add_argument("terms", nargs="*", help="Optional specific terms to search for (e.g. IRF, SOX).")
    parser.add_argument("--top", type=int, default=30, help="Number of top discovered TFs to show (default: 30).")
    
    args = parser.parse_args()
    report_stats(args.directory, args.terms, args.top)

if __name__ == "__main__":
    main()
