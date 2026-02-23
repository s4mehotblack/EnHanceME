import os
import sys
import glob

def report_stats(directory):
    if not os.path.isdir(directory):
        print(f"Error: {directory} is not a directory.")
        return

    # Use glob to find all .csv files
    csv_files = glob.glob(os.path.join(directory, "*.csv"))
    
    if not csv_files:
        print(f"No .csv files found in {directory}")
        return

    counts = {
        "IRF": 0,
        "STAT": 0,
        "ZNF": 0
    }
    total_elements = 0

    print(f"Analyzing {len(csv_files)} files in {directory}...")

    for file_path in csv_files:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                # Read header
                header = f.readline()
                if not header:
                    continue
                
                for line in f:
                    if line.strip():
                        total_elements += 1
                        # Logic matches 'grep TARGET' which counts lines containing the string
                        if "IRF" in line:
                            counts["IRF"] += 1
                        if "STAT" in line:
                            counts["STAT"] += 1
                        if "ZNF" in line:
                            counts["ZNF"] += 1
        except Exception as e:
            print(f"Could not read {file_path}: {e}")

    print("\nRegulatory Element Report:")
    print("-" * 40)
    print(f"{'Total Promoters/Enhancers':<30}: {total_elements}")
    print("-" * 40)
    
    for target, count in counts.items():
        percentage = (count / total_elements * 100) if total_elements > 0 else 0
        print(f"{target:<5}: {count:<10} ({percentage:>6.2f}%)")
    print("-" * 40)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python report_gene_stats.py <directory>")
        sys.exit(1)
    
    report_stats(sys.argv[1])
