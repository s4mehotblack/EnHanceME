#!/bin/bash

# Check if input file is provided
if [ $# -eq 0 ]; then
    echo "Usage: $0 <genes_list_file> [output_directory]"
    exit 1
fi

GENES_FILE=$1
OUT_DIR=${2:-"."}

if [ ! -f "$GENES_FILE" ]; then
    echo "Error: File $GENES_FILE not found."
    exit 1
fi

# Create output directory if it doesn't exist
if [ ! -d "$OUT_DIR" ]; then
    echo "Creating directory $OUT_DIR..."
    mkdir -p "$OUT_DIR"
fi

while IFS= read -r gene || [[ -n "$gene" ]]; do
    # Skip empty lines
    [[ -z "$gene" ]] && continue
    
    echo "Processing $gene..."
    
    # Run the python script with the --all flag and --outdir flag
    # Redirect stdout to a file in the output directory
    python3 get_gene_enchancers_promoters.py "$gene" --all --outdir "$OUT_DIR" > "${OUT_DIR}/${gene}.txt"
    
    echo "  Finished $gene. Saved to ${OUT_DIR}/${gene}.txt"
    
    # Wait for 30 seconds before the next call
    echo "  Waiting 2 seconds..."
    sleep 2
    
done < "$GENES_FILE"

echo "Batch processing complete."
