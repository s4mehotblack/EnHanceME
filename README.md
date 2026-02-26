# GeneHancer Regulatory Element Pipeline

A suite of integrated tools for fetching, filtering, and analyzing GeneHancer regulatory elements (enhancers and promoters) and their transcription factor binding sites (TFBSs) for human genes.

## Overview

This pipeline consists of several integrated tools:
1.  **`get_gene_enchancers_promoters.py`**: Queries Ensembl and UCSC APIs to find regulatory elements and TFBSs. Supports bulk fetching and offline reprocessing.
2.  **`run_batch_genes.sh`**: Automates retrieval for large gene lists using high-performance bulk processing.
3.  **`analyse_gene_interactions.py`**: Cross-references results to find common binding sites and interactions across genes.
4.  **`analyse_shared_elements.py`**: Identifies shared enhancer "hotspots" across your entire dataset.
5.  **`annotate_gwas_hits.py`**: Integrates your GWAS summary statistics directly into the regulatory reports.
6.  **`report_gene_stats.py`**: Performs a high-resolution audit of transcription factor prevalence and density across your gene set.
7.  **`make_tf_index.py`**: Generates the interactive **Mechanism Explorer Dashboard**.
8.  **`refresh_ui.py`**: Instantly updates the presentation layer (HTML) and synchronizes the dashboard across all results.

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
python3 annotate_gwas_hits.py -d Results_Dir -g my_study.regenie -l 894183 --qc-variants qced.var --threshold 7.3
```
- **Data Preservation**: The script always identifies the most significant SNP for every enhancer, regardless of the threshold.
- **Initial View**: The `--threshold` sets the **default** value used for the initial "GWAS HIT" tags in the reports and for the discovery alerts in your terminal.
- **Interactive**: You can still change this threshold dynamically in the browser later to explore different significance levels.

### 3. Identify Hotspots
```bash
python3 analyse_shared_elements.py -d Results_Dir -l 894183 -o shared_hotspots.html
```

## Advanced Usage

### 4. Offline Reprocessing & UI Updates
If you change the CSS or JS in `ui_core.py`, you can refresh all your HTML reports instantly without hitting the APIs or GWAS files:
```bash
python3 refresh_ui.py -d Results_Dir -l 894183
```

### 5. Mechanism Explorer Dashboard
The Dashboard provides a study-wide "Command Center" to search for regulatory patterns. It is automatically updated by `refresh_ui.py`, or can be generated manually:
```bash
python3 make_tf_index.py -d Batch_Results -o dashboard.html
```

### 6. Upgrading Old Data
Convert JSON files created before Feb 2026 to the modern "Data Bundle" format:
```bash
python3 upgrade_raw_data.py old_results_folder/
```

### 7. Transcription Factor Auditing
Quantify the prevalence and density of transcription factors across your results. 

```bash
# Basic audit of specific TF families (default view)
python3 report_gene_stats.py Results_Dir/ IRF STAT SOX

# Show the Top 30 discovered regulators
python3 report_gene_stats.py Results_Dir/ --top-regs

# Show high-density enhancers and complexity distribution
python3 report_gene_stats.py Results_Dir/ --density
```

## Documentation

- **[User Guide](./USER_GUIDE.md)**: Detailed explanation of columns, glossary, and how to explore your results.
- **[Troubleshooting](./TROUBLESHOOTING.md)**: Fixes for API stalls, encoding issues, and data discrepancies.
