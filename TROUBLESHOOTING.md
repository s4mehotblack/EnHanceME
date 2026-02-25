# Troubleshooting GeneHancer Scripts

This guide documents the procedures and shell commands used to investigate data discrepancies, API responses, and performance issues.

## 1. UI & Presentation Issues

### Odd Symbols (Mojibake)
If you see characters like `â‡` or `â€¦` in your reports:
- **Cause**: The browser is not interpreting the file as UTF-8.
- **Solution**: The new `ReportEngine` includes `<meta charset="UTF-8">` automatically. If you have old files, run:
  ```bash
  python3 fix_html_reports.py <directory>
  ```

### Sorting or Filters Not Working
- **Cause**: The JavaScript logic in old HTML files might be outdated or contain hangovers from previous versions.
- **Solution**: Completely reconstruct the UI from your source data (safest and best):
  ```bash
  python3 refresh_ui.py -d <directory> -l <locuszoom_id>
  ```

### Deep-Linking URL Issues
If you share a URL but the filters aren't applied:
- Ensure you copied the **entire** URL including the parameters (e.g., `?tf=SOX6&min_log10p=5.0`).
- Ensure the recipient is opening the file in a modern web browser.

## 2. Data & Accuracy Issues

### "No elements found" after reprocessing with --filter
- **Cause**: The old format did not capture "Interaction Metadata" (the `geneHancerInteractions` track). The `--filter` flag requires this data to justify keeping distal enhancers.
- **Result**: The script only keeps elements that physically overlap the gene (promoters).
- **Solution**: Run the reprocessor **without** the `--filter` flag, or re-fetch the gene from the API using the current version of the script.

### Missing Elements compared to GeneCards website
- **Cause**: Version mismatch. GeneCards.org uses GeneHancer v5.x, while UCSC (our API source) hosts v4.14. 
- **Check physical presence**: 
  ```bash
  python3 -c "import requests; r = requests.get('https://api.genome.ucsc.edu/getData/track?genome=hg38;track=geneHancerRegElements;chrom=chr1;start=71300000;end=72400000'); ..."
  ```

## 3. Performance & Logging

### Script Stalling at "Processing..."
- **Cause**: Usually an environment conflict with the `requests` library.
- **Solution**: We have migrated to `urllib.request` (Python Standard Library), which has resolved this issue. Ensure your script uses `api_get()` and not `requests.get()`.

### Verifying Progress
Run any script with the `-v` (verbose) flag to see real-time heartbeats for:
- API connection attempts
- GWAS scanning progress (updates every 1M variants)
- Discovery of new Lead SNPs
