# Troubleshooting GeneHancer Scripts

This guide documents the procedures and shell commands used to investigate data discrepancies, API responses, and performance issues within the GeneHancer pipeline.

## 1. Verifying Gene Coordinates (Ensembl)
If a gene is not found or its elements seem shifted, verify the coordinates Ensembl is providing.

```bash
# Replace 'NEGR1' with your gene symbol
curl -s "https://rest.ensembl.org/lookup/symbol/homo_sapiens/NEGR1?content-type=application/json" | jq .
```

## 2. Investigating Track Data (UCSC API)
The UCSC API is coordinate-based. To see exactly what data is present in a region, use the `getData/track` endpoint.

### Querying Regulatory Elements in a Window
Use this to check if a specific GHID physically exists in the UCSC database version.

```bash
# Example: Querying a 1MB region around NEGR1
python3 -c "import requests; 
r = requests.get('https://api.genome.ucsc.edu/getData/track?genome=hg38;track=geneHancerRegElements;chrom=chr1;start=71300000;end=72400000'); 
elements = r.json().get('geneHancerRegElements', []); 
target_ids = ['GH01J072366', 'GH01J072231']; 
found = [e for e in elements if e['name'] in target_ids]; 
for f in found: print(f)"
```

### Querying Interaction Metadata
If an element exists but doesn't appear in a filtered report, check if the interaction track explicitly links it to your gene.

```bash
# Check interactions for a specific gene in a region
python3 -c "import requests; 
r = requests.get('https://api.genome.ucsc.edu/getData/track?genome=hg38;track=geneHancerInteractions;chrom=chr1;start=71300000;end=72400000'); 
interactions = r.json().get('geneHancerInteractions', []); 
target_gene = 'NEGR1'; 
found = [i for i in interactions if i.get('geneName') == target_gene]; 
for f in found: print(f)"
```

## 3. Investigating API Structures
Endpoints for exploring available tracks and fields.

### Listing All Available Tracks
```bash
python3 -c "import requests; r = requests.get('https://api.genome.ucsc.edu/list/tracks?genome=hg38'); print(r.json())"
```

### Getting Track Schema (Column Names)
```bash
python3 -c "import requests; r = requests.get('https://api.genome.ucsc.edu/list/schema?genome=hg38;track=geneHancerRegElements'); print(r.json())"
```

## 4. Common Issues & Explanations

### Why is an element shown on GeneCards but missing from the script?
1.  **Version Mismatch**: GeneCards.org uses the latest GeneHancer (e.g., v5.x), while UCSC currently hosts an older version (v4.14). If the element was added in v5, the script cannot find it via UCSC.
2.  **Interaction Filtering**: If using `--filter`, the element must be explicitly linked to your gene in the `geneHancerInteractions` track. Often, UCSC's interaction map is less comprehensive than the GeneCards website.
3.  **Search Window**: If the element is >50kb away, it will be missed unless the `--window` parameter is increased.

### Script Stalling / Performance
If the script is taking a long time:
1.  **API Rate Limiting**: UCSC or Ensembl may be throttling requests.
2.  **Window Size**: Using `--window 1000000` (1MB) fetches significantly more data. Ensure you are using the optimized pre-fetching logic (refactored in Feb 2026) which queries the whole window once.
3.  **Verbose Logging**: Run with `-v` to see exactly which API call is hanging.

```bash
python3 get_gene_enchancers_promoters.py NEGR1 -v --window 1000000 --filter
```

## 5. Advanced Logic & Configuration

### Window Behavior
The `--window` parameter is **bidirectional**. If you specify `50000`, the script searches 50kb **upstream** of the gene start AND 50kb **downstream** of the gene end. The total span is `Gene Length + 100,000 bp`.

### LocusZoom Links
*   If LocusZoom links are missing from your reports, ensure you passed the `-l` or `--locuszoom` flag with a valid GWAS ID (e.g., `894183`).
*   If no ID is provided, the script defaults to plain text coordinates to avoid broken links.

### Report Visuals (HTML)
*   **Vertical Overruns**: If a row has too many TFBSs, it is now contained in a scrollable "pill" box to keep the table height manageable.
*   **Horizontal Overruns**: If the table is too wide for your screen, use the horizontal scrollbar on the `.table-wrapper` container. Headers are sticky and will stay at the top.

### Batch Script Logging
In previous versions, `run_batch_genes.sh` used `>` redirection to save logs. This has been **removed** because the Python script now automatically saves both `.txt` and `.html` files to the output directory. 
*   Check the console output for real-time progress.
*   Check the `{GENE}.txt` file in your output folder for the detailed API logs.

## 6. Offline Reprocessing Issues

### "No elements found" after reprocessing with --filter
If you are reprocessing data that was recently "upgraded" from the old format:
- **Cause**: The old format did not capture "Interaction Metadata" (the `geneHancerInteractions` track). The `--filter` flag requires this data to justify keeping distal enhancers.
- **Result**: The script only keeps elements that physically overlap the gene (promoters) and discards all others because it has no record of them targeting your gene.
- **Solution**: Run the reprocessor **without** the `--filter` flag. This will show all elements in the original search window. To get full interaction evidence, you must re-fetch the gene from the API using the current version of the script.

### JSON KeyError: 'symbol'
If you see a `KeyError: 'symbol'` when reprocessing:
- **Cause**: You are trying to process an older JSON schema directly.
- **Solution**: Run `python3 upgrade_raw_data.py <file>` first to convert it to the modern schema. The main script also includes a compatibility layer, but upgrading the file is safer for bulk runs.
