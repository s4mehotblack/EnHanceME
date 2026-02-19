import json
import os
import argparse

def upgrade_json(file_path, output_path=None):
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    upgraded_data = {}
    
    for symbol, gene_data in data.items():
        # Check if it's already in the new format (has gene_info)
        if 'gene_info' in gene_data:
            print(f"Gene {symbol} already in new format. Skipping.")
            upgraded_data[symbol] = gene_data
            continue
        
        print(f"Upgrading {symbol}...")
        
        # Map old fields to new schema
        # Old format: {'ensembl': {...}, 'ucsc_genehancer': {...}}
        new_bundle = {
            'gene_info': gene_data.get('ensembl'),
            'ensembl_reg': [], # Not available in old format
            'epd_promoters': [], # Not available in old format
            'window_tfbss': [], # Not available in old format
            'interactions': [], # Not available in old format
            'genehancer_elements': gene_data.get('ucsc_genehancer', {}).get('geneHancerRegElements', []),
            'raw_api_response': gene_data.get('ucsc_genehancer', {})
        }
        
        # Check for critical missing info
        if not new_bundle['gene_info']:
            print(f"Warning: Missing Ensembl info for {symbol}. Migration may be incomplete.")
        
        upgraded_data[symbol] = new_bundle

    if not output_path:
        output_path = file_path # Overwrite
        
    with open(output_path, 'w') as f:
        json.dump(upgraded_data, f, indent=2)
    
    print(f"Successfully upgraded {len(upgraded_data)} genes in {output_path}")

def main():
    parser = argparse.ArgumentParser(description="Upgrade old-format GeneHancer JSON data to the current schema.")
    parser.add_argument("input", help="Path to the JSON file or directory containing JSON files to upgrade.")
    parser.add_argument("-o", "--output", help="Path to save upgraded JSON (only for single file input).")
    
    args = parser.parse_args()
    
    if os.path.isdir(args.input):
        print(f"Scanning directory: {args.input}")
        json_files = [f for f in os.listdir(args.input) if f.startswith('raw_data_') and f.endswith('.json')]
        if not json_files:
            print("No matching 'raw_data_*.json' files found in directory.")
            return
        
        for filename in json_files:
            file_path = os.path.join(args.input, filename)
            print(f"\n--- Upgrading {filename} ---")
            upgrade_json(file_path)
    else:
        upgrade_json(args.input, args.output)

if __name__ == "__main__":
    main()
