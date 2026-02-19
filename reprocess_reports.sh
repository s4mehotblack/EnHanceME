#!/bin/bash

# Reprocesses all JSON files in a directory to regenerate HTML and Text reports.
# Useful for testing layout changes or filtering without calling the APIs.

if [ $# -lt 1 ]; then
    echo "Usage: $0 <source_directory> [locuszoom_id] [additional_args...]"
    echo "Example: $0 MyResults 894183 --filter"
    exit 1
fi

SOURCE_DIR=$1
LZ_ID=$2
# Shift twice to capture any remaining args as extra flags for the python script
shift 2
EXTRA_ARGS=$@

if [ ! -d "$SOURCE_DIR" ]; then
    echo "Error: Directory $SOURCE_DIR not found."
    exit 1
fi

# Prepare locuszoom argument
LZ_ARG=""
if [ -n "$LZ_ID" ]; then
    LZ_ARG="--locuszoom $LZ_ID"
fi

echo "Reprocessing all JSON files in $SOURCE_DIR..."

for json_file in "$SOURCE_DIR"/raw_data_*.json; do
    [ -e "$json_file" ] || continue
    
    echo "Processing $json_file..."
    
    # Call the main script with --json-input
    # Using --outdir same as source so it updates the files in place
    python3 get_gene_enchancers_promoters.py \
        --json-input "$json_file" \
        --outdir "$SOURCE_DIR" \
        --html \
        $LZ_ARG \
        $EXTRA_ARGS
done

echo "Reprocessing complete."
