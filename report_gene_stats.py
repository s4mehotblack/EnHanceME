import os
import pandas as pd
import argparse
from collections import Counter

def report_stats(directory, search_terms=None, top_n=30, show_top_regs=False, show_density=False):
    if not os.path.isdir(directory):
        print(f"Error: {directory} is not a directory.")
        return

    csv_files = [f for f in os.listdir(directory) 
                 if f.startswith('gene_regulatory_elements_') 
                 and f.endswith('.csv') 
                 and "_plus_" not in f 
                 and f != "results.csv"]
    
    if not csv_files:
        print(f"No individual gene CSV files found in {directory}")
        return

    # Metrics storage
    tf_event_counts = Counter()
    tf_element_counts = Counter()
    tf_gene_counts = Counter()
    element_densities = [] 
    
    total_elements = 0
    total_binding_sites = 0
    total_genes = len(csv_files)
    
    print(f"Analyzing {total_genes} genes in {directory}...")

    for filename in csv_files:
        file_path = os.path.join(directory, filename)
        try:
            df = pd.read_csv(file_path)
            if df.empty or 'TFBSs' not in df.columns: continue
            
            total_elements += len(df)
            gene_seen_tfs = set()
            
            for _, row in df.iterrows():
                tfbs_str = str(row.get('TFBSs', ''))
                if pd.isna(tfbs_str) or tfbs_str.lower() in ['none', '-']:
                    element_densities.append((row['GHID'], row['Symbol'], 0, row['GHtype'], row['Elite']))
                    continue
                
                tfs = [t.strip() for t in tfbs_str.split(',') if t.strip()]
                tf_count = len(tfs)
                total_binding_sites += tf_count
                element_densities.append((row['GHID'], row['Symbol'], tf_count, row['GHtype'], row['Elite']))
                
                tf_event_counts.update(tfs)
                for tf in set(tfs):
                    tf_element_counts[tf] += 1
                    gene_seen_tfs.add(tf)
            
            for tf in gene_seen_tfs: tf_gene_counts[tf] += 1
                
        except Exception as e: print(f"  Warning: Could not read {filename}: {e}")

    if total_elements == 0: return

    print("\n" + "="*95)
    print(f"{'TRANSCRIPTION FACTOR REGULATORY AUDIT':^95}")
    print("="*95)
    print(f"  Total Genes: {total_genes:<8} | Total Elements: {total_elements:<8} | Total Binding Sites: {total_binding_sites:<8}")
    print(f"  Unique TFs:  {len(tf_event_counts):<8} | Avg Sites/Elem: {total_binding_sites/total_elements:<8.1f}")
    print("-" * 95)
    print(f"{'TF Name':<18} | {'Density (Events)':<18} | {'Frequency (Elems)':<18} | {'Gene Coverage':<18}")
    print("-" * 95)

    def print_row(name, events, elements, genes):
        dens_pct = (events / total_elements * 100)
        freq_pct = (elements / total_elements * 100)
        cov_pct = (genes / total_genes * 100)
        print(f"{name:<18} | {events:<5} ({dens_pct:>5.1f}%) | {elements:<5} ({freq_pct:>5.1f}%) | {genes:<3}/{total_genes:<3} ({cov_pct:>5.1f}%)")

    # Always show Targeted Search if terms provided
    if search_terms:
        print(f"TARGETED SEARCHES:")
        for term in search_terms:
            matching = [tf for tf in tf_event_counts.keys() if term.lower() in tf.lower()]
            print_row(f"*{term}", sum(tf_event_counts[tf] for tf in matching), sum(tf_element_counts[tf] for tf in matching), sum(tf_gene_counts[tf] for tf in matching))
        print("-" * 95)

    # Optional: Top Regulators
    if show_top_regs:
        print(f"TOP {top_n} DISCOVERED REGULATORS:")
        for tf, _ in tf_event_counts.most_common(top_n):
            print_row(tf, tf_event_counts[tf], tf_element_counts[tf], tf_gene_counts[tf])
        print("-" * 95)
    
    # Optional: Element Density
    if show_density:
        print(f"HIGH-DENSITY REGULATORY ELEMENTS (TOP 15):")
        print(f"{'GHID':<15} | {'Gene':<10} | {'Sites':<6} | {'Type':<18} | {'Elite'}")
        for ghid, symbol, count, ghtype, elite in sorted(element_densities, key=lambda x: x[2], reverse=True)[:15]:
            print(f"{ghid:<15} | {symbol:<10} | {count:<6} | {ghtype:<18} | {elite}")
        
        print(f"\nCOMPLEXITY DISTRIBUTION:")
        complexity = Counter()
        for d in element_densities:
            c = d[2]
            if c == 0: cat = "None (0)"
            elif c <= 5: cat = "Simple (1-5)"
            elif c <= 20: cat = "Moderate (6-20)"
            elif c <= 50: cat = "Complex (21-50)"
            else: cat = "High-Density (50+)"
            complexity[cat] += 1
        for cat in ["None (0)", "Simple (1-5)", "Moderate (6-20)", "Complex (21-50)", "High-Density (50+)"]:
            count = complexity[cat]
            print(f"  {cat:<20}: {count:<5} ({count/total_elements*100:>5.1f}%)")
        print("-" * 95)

    print("="*95 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Audit Transcription Factor profiles.")
    parser.add_argument("directory", help="Directory with CSV files.")
    parser.add_argument("terms", nargs="*", help="Specific terms to search for.")
    parser.add_argument("--top-regs", action="store_true", help="Show the top 30 discovered regulators.")
    parser.add_argument("--density", action="store_true", help="Show high-density elements and distribution.")
    parser.add_argument("--top", type=int, default=30, help="Limit for --top-regs.")
    args = parser.parse_args()
    report_stats(args.directory, args.terms, args.top, args.top_regs, args.density)

if __name__ == "__main__": main()
