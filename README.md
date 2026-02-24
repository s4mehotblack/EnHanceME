# GeneHancer Regulatory Element Pipeline

A suite of tools for fetching, filtering, and analyzing GeneHancer regulatory elements (enhancers and promoters) and their transcription factor binding sites (TFBSs) for human genes.

## Overview

This pipeline consists of several integrated tools:
1.  **`get_gene_enchancers_promoters.py`**: Queries Ensembl and UCSC APIs to find regulatory elements and TFBSs. Supports bulk fetching and offline reprocessing.
2.  **`run_batch_genes.sh`**: Automates retrieval for large gene lists using high-performance bulk processing.
3.  **`analyse_gene_interactions.py`**: Cross-references results to find common binding sites and interactions across genes.
4.  **`analyse_shared_elements.py`**: Identifies shared enhancer "hotspots" across your entire dataset.
5.  **`annotate_gwas_hits.py`**: Integrates your GWAS summary statistics directly into the regulatory reports.

## Features

- **Distant Enhancer Capture**: Uses the `geneHancerInteractions` track to find elements up to 1MB away that explicitly target your gene of interest.
- **Smart Filtering**: Optionally filters results to show only elements with proven interactions or physical overlaps.
- **Interactive Visual Reports**: 
    - **Bi-directional Sorting**: Click any column header to toggle ascending/descending order.
    - **TFBS Pills**: Transcription factors are displayed in a clean, scrollable "pill" layout.
    - **Sticky Headers**: Column titles stay visible as you scroll through large tables.
    - **Dynamic Linking**: Built-in navigation between genes, shared hotspots, and LocusZoom.
- **LocusZoom Integration**: Automatically generates dynamic links to LocusZoom using a custom GWAS ID.
- **Performance Optimized**: Uses pre-fetching logic and `urllib` to eliminate network stalls and minimize API overhead.

## Installation

Ensure you have the required dependencies installed:

```bash
pip install -r requirements.txt
```

*Required: `requests`, `pandas`.*

## Usage

### 1. Fetching Data for Specific Genes

Use the Python script to fetch data for one or more genes.

```bash
# Basic usage for a single gene
python3 get_gene_enchancers_promoters.py SOX6 --html --outdir MyResults

# Fetch with a 1MB window and filter for explicit targets
python3 get_gene_enchancers_promoters.py NEGR1 --window 1000000 --filter --html --outdir MyResults

# Include LocusZoom links for a specific GWAS ID
python3 get_gene_enchancers_promoters.py SOX6 -l 894183 --html
```

**Key Arguments:**
- `-w, --window`: Search distance upstream/downstream (default: 50,000).
- `-f, --filter`: Only show elements that explicitly target the gene.
- `-l, --locuszoom`: Provide a GWAS ID to enable LocusZoom links.
- `--html`: Generate a detailed HTML report for each gene.
- `-v, --verbose`: Enable detailed logging of API calls.

### 2. Batch Processing

Process a newline-separated file of gene symbols automatically.

```bash
# Usage: ./run_batch_genes.sh <genes_file> <output_dir> [locuszoom_id]
./run_batch_genes.sh candidate_genes.txt Batch_Results 894183
```

This will create a folder named `Batch_Results` containing:
- `{GENE}.txt`: Detailed log and human-readable report.
- `{GENE}.html`: Modern visual report with interactive sorting.
- `gene_regulatory_elements_{GENE}.csv`: Individual data file (used for downstream annotation).
- `gene_regulatory_elements_...csv`: Consolidated raw data for the entire batch.
- `raw_data_...json`: The "Data Bundle" used for offline reprocessing.

### 3. Offline Reprocessing

The script uses a **"Data Bundle"** format (stored in JSON) that saves the raw responses from all APIs (Regulatory Elements, Interactions, TFBS, etc.). This allows you to regenerate reports or change analysis logic without hitting the network.

```bash
# Reprocess a single JSON bundle
python3 get_gene_enchancers_promoters.py --json-input MyResults/raw_data_SOX6.json --html --filter

# Bulk reprocess an entire directory
./reprocess_reports.sh Batch_Results 894183 --filter
```

**Benefits of Reprocessing:**
- **Instant Layout Testing**: Update HTML/CSS styling across all genes instantly.
- **Toggle Filtering**: Switch between showing all nearby elements and only confirmed targets (`--filter`).
- **Adjust Window**: Reduce the search window size offline (must be smaller than the original fetched window).

### 4. Upgrading Old Data

If you have JSON files created before Feb 2026, they use an older format. Use the upgrade script to make them compatible with the new pipeline. Supports both single files and entire directories.

```bash
# Upgrade a single file
python3 upgrade_raw_data.py old_results/raw_data_SOX6.json

# Upgrade an entire folder in-place
python3 upgrade_raw_data.py old_results/
```

### 5. Identifying Shared Hotspots

Use the "Shared Elements" script to find regulatory elements that appear in the results for multiple genes. This helps identify common "hotspots" in your dataset.

```bash
# Analyze shared enhancers in a directory
python3 analyse_shared_elements.py -d Batch_Results -l 894183 -o shared_hotspots.html
```

### 6. Annotating GWAS Hits

Streamline your analysis by cross-referencing your regulatory elements with GWAS summary statistics (in `regenie` format). This identifies which enhancers contain significant SNPs from your study.

```bash
# Annotate results with GWAS significance and QC filtering
python3 annotate_gwas_hits.py -d Batch_Results -g my_study.regenie --threshold 7.3 --qc-variants gwas_qced.var -l 894183
```

This generates a new `{GENE}_annotated.html` report for each gene with a prominent "GWAS HIT" flag for elements meeting your significance threshold. The optional `--qc-variants` flag ensures only high-quality, validated SNPs are used for flagging.

### 7. Analyzing Interactions

Analyze the generated CSV files to see how your candidate genes might regulate each other or share common targets.

```bash
# Analyze a single gene's impact across the batch directory
python3 analyse_gene_interactions.py -g SOX6 -d Batch_Results --html --expand

# Analyze an entire list of genes against the batch directory
python3 analyse_gene_interactions.py -i candidate_genes.txt -d Batch_Results --html --expand
```

**Key Arguments:**
- `-i, --input`: Path to a text file of candidate genes.
- `-g, --gene`: Analyze a single gene symbol.
- `-d, --dir`: The directory containing your batch results (.csv files).
- `--expand`: Include full details of the elements in the report.
- `--html`: Generate a visual interaction report.

## Troubleshooting

For detailed info on API errors, missing data, or visual issues, please refer to [TROUBLESHOOTING.md](./TROUBLESHOOTING.md).
