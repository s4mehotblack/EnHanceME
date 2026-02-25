# GeneHancer Regulatory Element Pipeline

A suite of integrated tools for fetching, filtering, and analyzing GeneHancer regulatory elements (enhancers and promoters) and their transcription factor binding sites (TFBSs) for human genes.

## Overview

This pipeline consists of several integrated tools:
1.  **`get_gene_enchancers_promoters.py`**: Queries Ensembl and UCSC APIs to find regulatory elements and TFBSs. Supports bulk fetching and offline reprocessing.
2.  **`run_batch_genes.sh`**: Automates retrieval for large gene lists using high-performance bulk processing.
3.  **`analyse_gene_interactions.py`**: Cross-references results to find common binding sites and interactions across genes.
4.  **`analyse_shared_elements.py`**: Identifies shared enhancer "hotspots" across your entire dataset.
5.  **`annotate_gwas_hits.py`**: Integrates your GWAS summary statistics directly into the regulatory reports.
6.  **`refresh_ui.py`**: Instantly updates the presentation layer (HTML) across all results without hitting APIs or GWAS files.

## Key Features

- **Interactive Visual Reports**: 
    - **Dynamic Significance**: Change GWAS thresholds in the browser to instantly update "Hit" flags.
    - **Multi-TF Filter**: Search for multiple transcription factors at once (e.g., "SOX6, GATA1").
    - **Deep Linking**: Share specific filtered views simply by copying the browser URL.
    - **Pill Layout**: Modern, scrollable layout for TFBSs and associated genes.
- **Distant Enhancer Capture**: Uses the `geneHancerInteractions` track to find elements up to 1MB away explicitly targeting your gene.
- **QC-Aware**: Optionally filter your GWAS results against a list of approved (QCed) variant IDs.
- **Performance Optimized**: Built-in connection persistence and pre-fetching to prevent network stalls.

## Quick Start

### 1. Fetch Data
```bash
./run_batch_genes.sh my_genes.txt Results_Dir 894183
```

### 2. Annotate with GWAS
```bash
python3 annotate_gwas_hits.py -d Results_Dir -g my_study.regenie -l 894183 --qc-variants qced.var
```

### 3. Identify Hotspots
```bash
python3 analyse_shared_elements.py -d Results_Dir -l 894183 -o shared_hotspots.html
```

## Documentation

- **[User Guide](./USER_GUIDE.md)**: Detailed explanation of columns, glossary, and how to explore your results.
- **[Troubleshooting](./TROUBLESHOOTING.md)**: Fixes for API stalls, encoding issues, and data discrepancies.
