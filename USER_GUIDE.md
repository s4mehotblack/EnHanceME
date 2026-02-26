# A New Web Resource for Exploring DecodeME & PrecisionLife Regulatory Elements

Hi there! Welcome to this resource. 

This project started as a bit of a personal deep-dive into the world of **regulatory elements**—the "switches" that control how and when our genes are expressed. I first stumbled across the GeneHancer data on the GeneCards website and started manually looking up the locations of these switches on LocusZoom to see how they aligned with the DecodeME results.

Honestly? Doing that manually for every single element was incredibly time-consuming. I decided to try and knock up a way to automate those links, and... well, things got a bit out of hand! As I found more and more interesting information to include, the tool grew into the set of web reports you see here today, covering both the **DecodeME** and **PrecisionLife** gene sets. 

I’ve already found some things that are really interesting (and a few things I *thought* were interesting but turned out not to be!), and I’m sure there’s lots more left to discover. The more eyes we have on this data, the better.

---

## 1. What exactly are we looking at?

A GWAS (Genome-Wide Association Study) tells us which genes are associated with a disease like ME/CFS, but it doesn't necessarily tell us *how* they are involved. To understand that, we usually look at things like MAGMA or eQTL data.

**So why is this different?**
It’s about the **hardware**. 
*   **MAGMA** tells us if a gene is statistically significant.
*   **eQTLs** show us a correlation (e.g., "when this SNP changes, the gene volume goes up").
*   **This Resource** shows you the **physical machinery**. We are looking at the specific "start buttons" and "volume knobs" and the proteins that physically grab onto them. 

By triangulating these—seeing a statistical "hit" in a location that we now know physically acts as a volume booster—we move from a simple statistical association to a specific biological mechanism.

### Learn the Basics:
If you're new to these concepts, these are some great places to start:
*   **[Khan Academy: Intro to Gene Regulation](https://www.khanacademy.org/science/ap-biology/gene-expression-and-regulation/regulation-of-gene-expression-and-cell-specialization/v/gene-regulation)** (Video)
*   **[Nature Education: Promoters and Enhancers](https://www.nature.com/scitable/topicpage/transcription-factors-and-transcriptional-control-in-eukaryotic-1046/)** (Article)
*   **[YouTube: What are Transcription Factors?](https://www.youtube.com/watch?v=6Y9XInUm_So)** (Short Video)

---

## 2. Using the Mechanism Explorer Dashboard

The `dashboard.html` file serves as your "Command Center" for the entire study. Instead of opening individual gene reports one-by-one, you can use the dashboard to find exactly what you are looking for.

### Search by Protein Family
Curious about a specific family of proteins? Type a prefix like `SOX` or `IRF` into the TF search box.
*   The dashboard will instantly filter the list to show only genes that have a matching binding site.
*   It displays the **Best Match** p-value for that TF family right on the gene card.

### Study-Wide Thresholds
Set a global significance threshold (e.g., `7.301`). 
*   Check **Significant Only** to hide any gene that doesn't have a GWAS hit matching your current TF search.
*   This allows you to quickly answer questions like: *"Which genes have genome-wide significant IRF binding sites?"*

### Seamless Navigation
When you click a gene card on the dashboard, it opens the specific report with your **TF search and p-value threshold already applied**. You can move back and forth between the dashboard and reports without losing your settings.

---

## 3. How to use these reports

The reports aggregate information on every known enhancer and promoter for our candidate genes. Here’s what you can do:

### Direct LocusZoom Links
Click the **Location** in any row to jump straight to that exact spot in the DecodeME LocusZoom. You can instantly see if a "hit" in our study overlaps with a specific control switch.

### Dynamic Exploration & Thresholds
*   **Initial Configuration**: When the annotation script is run, the `--threshold` you provide sets the "Starting Point" for the report and determines which SNPs are interesting enough to report to the terminal during the scan.
*   **No Data Loss**: The script always saves the *most significant* SNP for every single enhancer to the CSV, even if it doesn't meet your threshold.
*   **Live Updates**: Once you open the report, you can change the `-log10(P)` box to instantly update which enhancers are flagged as GWAS "Hits." This allows you to explore different levels of evidence (e.g., genome-wide vs. suggestive) without re-running any scripts.
3.  **GeneHancer Scores & 'Elite' status**: This tells you how confident the database is that the switch actually belongs to that gene.
4.  **Association Evidence**: This shows *why* we think an enhancer 500kb away is linked to a gene—was it detected via 3D DNA looping (**Hi-C**) or because the enhancer and gene "pulse" together (**eQTL**)?
5.  **Cross-Gene Patterns**: Use the "Shared Hotspots" report to see if multiple candidate genes are being controlled by the same "master" regulatory element.

---

## 3. Glossary for the Curious

*   **Enhancer**: A genomic "volume knob" that can be far away from the gene it controls.
*   **Promoter**: The "start button" located right at the beginning of a gene.
*   **Transcription Factor (TF)**: The "finger" that presses the button. It's a protein that binds to DNA to turn a gene on or off.
*   **SNP**: A single "letter" change in our DNA code.
*   **Lead SNP**: The "highest peak" or most significant variant in a specific region.

### 5. Auditing the Regulatory Landscape

If you want to step back and look at your entire gene set as a whole, use the `report_gene_stats.py` tool. It provides a high-resolution audit of which proteins are most active across your results.

**A Note on Resolution**: Unlike standard summaries that might just say "TF X binds here," this tool uses the raw physical binding data. It provides three specific metrics to help you understand the "intensity" of regulation:

1.  **Density (Events)**: This counts every single physical binding site. If a protein binds at three different spots within one enhancer, it counts as three. A value over 100% means that, on average, the protein binds multiple times per enhancer in your study.
2.  **Frequency (Elems)**: This counts how many unique enhancers or promoters contain the protein at least once. This tells you how common that "switch type" is.
3.  **Gene Coverage**: This tells you how many unique genes in your entire list are touched by this protein. 

**Toggling Detail**:
-   Use `--top-regs` to reveal the ranked Top 30 proteins discovered in your study.
-   Use `--density` to reveal the most complex "High-Density" enhancers and a breakdown of regulatory complexity.

---

## 6. A Note on Shortcomings (The "Honest" Section)

I want to be clear about what this tool is and isn't:
*   **Better Tools Exist**: There are definitely more sophisticated ways to get this data. I’ve been pointed toward some "professional" bioinformatics tools and hope to explore them in the future.
*   **Data Age**: The API I use doesn't have the absolute latest GeneHancer version (v5.x). I requested access to the newest data, but haven't heard back yet—likely because I’m not an "official" academic.
*   **The Process**: I don’t always 100% understand every line of code I’m writing! I use AI agents to help build these tools. I test them thoroughly and check the logic, but there may still be implementation errors. 

That said, this is the process that allows me to build anything at all, and I hope that by sharing it, we can all find something interesting together. Happy exploring!
