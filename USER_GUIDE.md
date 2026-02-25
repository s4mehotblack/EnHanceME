# GeneHancer Pipeline: User Guide

Welcome to the GeneHancer Regulatory Element Pipeline. This tool helps researchers identify and analyze the "switches" (enhancers and promoters) that control gene expression, specifically focused on human genetics and GWAS follow-up.

---

## 1. Getting Started: Exploring Your Results

After running the pipeline, your results folder will contain interactive HTML reports for every gene. Open these in any web browser to begin your investigation.

### Interactive Features:
*   **Significance Threshold**: Change the `-log10(P)` box to instantly update which enhancers are flagged as GWAS "Hits."
*   **Show Hits Only**: Check this box to hide background enhancers and focus only on significant findings.
*   **TF Filter**: Type a transcription factor (e.g., `SOX6`) to see only enhancers where that protein binds. You can enter multiple TFs separated by commas (`SOX6, GATA1`) to find elements binding **either** protein.
*   **Sorting**: Click any column header to sort by score, p-value, or location.
*   **Shareable Views**: The URL in your browser address bar updates automatically as you filter. Copy and paste this URL to share a specific view with colleagues.

---

## 2. Understanding the Columns

| Column | Description |
| :--- | :--- |
| **GHID** | The unique identifier from the GeneHancer database. |
| **GWAS Hit** | **YES** if an enhancer contains a SNP from your study that meets your chosen threshold. |
| **Lead SNP** | The identifier (rsID) of the most significant SNP found within that enhancer region. |
| **-log10P** | The significance of the Lead SNP. A value of `7.301` corresponds to genome-wide significance ($5 	imes 10^{-8}$). |
| **Type** | Whether the element is a **Promoter** (near the gene start) or an **Enhancer** (can be distant). |
| **Score** | The confidence score from GeneHancer (higher is better). |
| **Elite** | **Elite** elements have high-confidence evidence from multiple genomic sources. |
| **Association** | The evidence linking this element to your gene (e.g., **eQTL** if it correlates with expression, or **Hi-C** if 3D looping was detected). |
| **Location** | Genomic coordinates. Click to open the **LocusZoom** view for this specific region. |
| **TFBSs** | A list of **Transcription Factor Binding Sites**. These are the proteins that physically bind to this DNA switch. |

---

## 3. Glossary of Terms

*   **Enhancer**: A short region of DNA that acts like a "volume knob," increasing the expression of a specific gene, even from a long distance away.
*   **Promoter**: The DNA region directly at the start of a gene where the machinery for "reading" the gene attaches.
*   **Transcription Factor (TF)**: A protein that binds to specific DNA sequences (TFBSs) to turn genes on or off. 
*   **GWAS (Genome-Wide Association Study)**: A study that identifies DNA variants (SNPs) associated with a specific trait or disease.
*   **SNP (Single Nucleotide Polymorphism)**: A single "letter" change in the DNA sequence at a specific location.
*   **eQTL (Expression Quantitative Trait Locus)**: A variant that is statistically linked to changes in the expression level of a gene.
*   **Hi-C**: A lab technique used to map how DNA folds in 3D, identifying distal enhancers that physically touch their target genes.

---

## 4. Real-World Exploration Examples

### Example A: Finding the strongest candidates
1.  Open `SOX6.html`.
2.  Set the **Threshold** to `7.301`.
3.  Check **Show hits only**.
4.  Sort by **Score** (Descending).
5.  *Result*: You now see the highest-confidence "Elite" enhancers that are also statistically significant in your GWAS.

### Example B: Shared Hotspots
1.  Open `shared_elements_report.html`.
2.  Sort by **Gene Count**.
3.  Look for an element targeting 5 or 6 different genes in your set.
4.  Click the **Location** link to see if there is a massive GWAS peak at that shared location.

### Example C: Specific Regulatory Pathways
1.  Open your interaction report.
2.  Type `CTCF` into the **Filter by TF** box.
3.  *Result*: CTCF is a "master weaver" of 3D DNA structure. You are now looking at the architectural anchors of your gene set's regulation.
