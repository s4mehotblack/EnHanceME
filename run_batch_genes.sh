#!/bin/bash

# Check if input file is provided
if [ $# -eq 0 ]; then
    echo "Usage: $0 <genes_list_file>"
    exit 1
fi

GENES_FILE=$1

if [ ! -f "$GENES_FILE" ]; then
    echo "Error: File $GENES_FILE not found."
    exit 1
fi

# Create a directory for individual gene text reports if desired, 
# or just save them in the current directory as requested.

while IFS= read -r gene || [[ -n "$gene" ]]; do
    # Skip empty lines
    [[ -z "$gene" ]] && continue
    
    echo "Processing $gene..."
    
    # Run the python script with the --all flag and redirect output
    # Using python3 explicitly
    python3 get_gene_enchancers_promoters.py "$gene" --all > "${gene}.txt"
    
    echo "  Finished $gene. Saved to ${gene}.txt"
    
    # Wait for 30 seconds before the next call
    echo "  Waiting 2 seconds..."
    sleep 2
    
done < "$GENES_FILE"

echo "Batch processing complete."
