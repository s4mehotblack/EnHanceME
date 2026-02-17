#!/bin/bash

# Check if input file is provided
if [ $# -eq 0 ]; then
    echo "Usage: $0 <genes_list_file> [output_directory] [locuszoom_id]"
    exit 1
fi

GENES_FILE=$1
OUT_DIR=${2:-"."}
LZ_ID=$3

if [ ! -f "$GENES_FILE" ]; then
    echo "Error: File $GENES_FILE not found."
    exit 1
fi

# Create output directory if it doesn't exist
if [ ! -d "$OUT_DIR" ]; then
    echo "Creating directory $OUT_DIR..."
    mkdir -p "$OUT_DIR"
fi

# Prepare locuszoom argument if ID is provided
LZ_ARG=""
if [ -n "$LZ_ID" ]; then
    LZ_ARG="--locuszoom $LZ_ID"
fi

while IFS= read -r gene || [[ -n "$gene" ]]; do
    # Skip empty lines
    [[ -z "$gene" ]] && continue
    
    echo "Processing $gene..."
    
    # Run the python script with all relevant flags including --filter
    # Note: Redirection is removed as the python script now saves its own .txt file
    python3 get_gene_enchancers_promoters.py "$gene" --all --outdir "$OUT_DIR" --html $LZ_ARG -v --filter --window 1000000
    
    echo "  Finished $gene. Reports saved in $OUT_DIR"
    
    # Wait for 30 seconds before the next call
    echo "  Waiting 2 seconds..."
    sleep 2
    
done < "$GENES_FILE"

echo "Batch processing complete."
