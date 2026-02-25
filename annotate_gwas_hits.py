import os
import pandas as pd
import argparse
import re
from ui_core import ReportEngine

def main():
    parser = argparse.ArgumentParser(description="Annotate regulatory elements with GWAS hits.")
    parser.add_argument("-d", "--dir", required=True, help="Directory with individual CSV files.")
    parser.add_argument("-g", "--gwas", required=True, help="GWAS regenie file.")
    parser.add_argument("-t", "--threshold", type=float, default=7.301)
    parser.add_argument("-l", "--locuszoom")
    parser.add_argument("--qc-variants", help="Path to QC variant list.")
    args = parser.parse_args()

    if not os.path.exists(args.dir): return

    qc_set = None
    if args.qc_variants and os.path.exists(args.qc_variants):
        qc_df = pd.read_csv(args.qc_variants, sep=r'\s+')
        qc_set = set(qc_df.iloc[:, 0]) # Assume ID is first column if not named

    csv_files = [f for f in os.listdir(args.dir) if f.startswith('gene_regulatory_elements_') and f.endswith('.csv') and "_plus_" not in f]
    
    regions, all_dfs = [], {}
    coord_pattern = re.compile(r'chrom=([\w\d]+)&start=(\d+)&end=(\d+)')

    for f in csv_files:
        df = pd.read_csv(os.path.join(args.dir, f))
        all_dfs[f] = df
        for _, row in df.iterrows():
            loc = str(row['Location'])
            m = coord_pattern.search(loc) or re.search(r'chr([\w\d]+):(\d+)-(\d+)', loc)
            if m:
                regions.append({'chrom': m.group(1).replace('chr',''), 'start': int(m.group(2)), 'end': int(m.group(3)), 'ghid': row['GHID']})
    
    if not regions: return
    
    print(f"Reading GWAS file: {args.gwas}...")
    hit_map = {r['ghid']: {'snp': 'None', 'log10p': 0.0} for r in regions}
    unique_chroms = set(r['chrom'] for r in regions)

    total_rows = 0
    try:
        for chunk in pd.read_csv(args.gwas, sep=r'\s+', chunksize=200000, usecols=['CHROM', 'GENPOS', 'ID', 'LOG10P']):
            total_rows += len(chunk)
            if total_rows % 1000000 == 0:
                print(f"  [Progress] Scanned {total_rows:,} variants...")

            chunk['CHROM'] = chunk['CHROM'].astype(str).str.replace('chr', '')
            filtered = chunk[chunk['CHROM'].isin(unique_chroms)]
            if qc_set: filtered = filtered[filtered['ID'].isin(qc_set)]
            if filtered.empty: continue

            for r in regions:
                ghid = r['ghid']
                mask = (filtered['CHROM'] == r['chrom']) & (filtered['GENPOS'] >= r['start']) & (filtered['GENPOS'] <= r['end'])
                snps = filtered[mask]
                if not snps.empty:
                    lead = snps.loc[snps['LOG10P'].idxmax()]
                    if lead['LOG10P'] > hit_map[ghid]['log10p']:
                        if lead['LOG10P'] >= args.threshold and hit_map[ghid]['log10p'] < args.threshold:
                            print(f"  [New Lead SNP] {ghid}: {lead['ID']} (log10P: {lead['LOG10P']:.4f})")
                        hit_map[ghid] = {'snp': lead['ID'], 'log10p': lead['LOG10P']}
    except Exception as e: print(f"Error: {e}"); return

    print(f"Final count: {total_rows:,} variants scanned.")
    print("\nUpdating reports...")
    for f, df in all_dfs.items():
        df['GWAS_Lead_SNP'] = df['GHID'].map(lambda x: hit_map[x]['snp'])
        df['GWAS_Log10P'] = df['GHID'].map(lambda x: hit_map[x]['log10p'])
        df.to_csv(os.path.join(args.dir, f), index=False)
        
        symbol = str(df['Symbol'].iloc[0])
        ReportEngine.generate_report(
            df, 
            f"GWAS Annotated: {symbol}", 
            {
                "Gene": df['Name'].iloc[0], 
                "Significance Threshold: -log10(P) \u2265": args.threshold
            }, 
            os.path.join(args.dir, f"{symbol}.html"),
            locuszoom_id=args.locuszoom,
            gwas_threshold=args.threshold
        )
        print(f"  -> {args.dir}/{symbol}.html")

if __name__ == "__main__": main()
