import os
import sys
import glob
import argparse

def report_stats(directory, search_terms):
    if not os.path.isdir(directory):
        print(f"Error: {directory} is not a directory.")
        return

    # Use glob to find all .csv files
    csv_files = [f for f in os.listdir(directory) if f.endswith('.csv') and "_plus_" not in f]
    
    if not csv_files:
        print(f"No .csv files found in {directory}")
        return

    counts = {term: 0 for term in search_terms}
    total_elements = 0

    print(f"Analyzing {len(csv_files)} files in {directory}...")
    print(f"Searching for terms: {', '.join(search_terms)}")

    for filename in csv_files:
        file_path = os.path.join(directory, filename)
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                # Read header
                header = f.readline()
                if not header:
                    continue
                
                for line in f:
                    if line.strip():
                        total_elements += 1
                        for term in search_terms:
                            if term in line:
                                counts[term] += 1
        except Exception as e:
            print(f"Could not read {file_path}: {e}")

    print("\nRegulatory Element Report:")
    print("-" * 40)
    print(f"{'Total Promoters/Enhancers':<30}: {total_elements}")
    print("-" * 40)
    
    for target, count in counts.items():
        percentage = (count / total_elements * 100) if total_elements > 0 else 0
        print(f"{target:<10}: {count:<10} ({percentage:>6.2f}%)")
    print("-" * 40)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Report stats on regulatory elements in CSV files.")
    parser.add_argument("directory", help="Directory containing .csv files.")
    parser.add_argument("terms", nargs="*", default=["IRF", "STAT", "ZNF"], help="Terms to search for (default: IRF, STAT, ZNF).")
    
    args = parser.parse_args()
    
    report_stats(args.directory, args.terms)
