import os
import pandas as pd
import json
import argparse
import html

def generate_index_data(directory):
    """Scans CSV files and builds a TF-to-Pvalue map for every gene."""
    csv_files = [f for f in os.listdir(directory) if f.startswith('gene_regulatory_elements_') and f.endswith('.csv') and "_plus_" not in f]
    
    gene_index = {}
    
    for filename in csv_files:
        path = os.path.join(directory, filename)
        try:
            df = pd.read_csv(path)
            if df.empty: continue
            
            symbol = str(df['Symbol'].iloc[0])
            name = str(df['Name'].iloc[0]) if 'Name' in df.columns else symbol
            
            tf_map = {}
            max_p_overall = 0
            
            for _, row in df.iterrows():
                log10p = row.get('GWAS_Log10P', 0)
                if pd.isna(log10p): log10p = 0
                max_p_overall = max(max_p_overall, log10p)
                
                tfbs_str = str(row.get('TFBSs', ''))
                if pd.isna(tfbs_str) or tfbs_str.lower() in ['none', '-']:
                    continue
                
                tfs = [t.strip() for t in tfbs_str.split(',') if t.strip()]
                for tf in tfs:
                    tf_map[tf] = max(tf_map.get(tf, 0), log10p)
            
            gene_index[symbol] = {
                "name": name,
                "max_p": max_p_overall,
                "tf_map": tf_map
            }
            
        except Exception as e:
            print(f"Error indexing {filename}: {e}")
            
    return gene_index

def write_dashboard_html(output_path, title):
    html_template = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>REPLACE_TITLE</title>
    <style>
        body { font-family: sans-serif; margin: 0; line-height: 1.6; color: #333; background: #f4f7f6; }
        header { background: #2c3e50; color: white; padding: 40px 20px; text-align: center; }
        .container { max-width: 1000px; margin: -30px auto 40px; padding: 0 20px; }
        .intro-card { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); margin-bottom: 30px; }
        
        .controls { 
            background: #eef2f7; padding: 20px; border-radius: 8px; border: 1px solid #d1d9e1;
            display: flex; flex-wrap: wrap; gap: 20px; align-items: flex-end; margin-bottom: 30px;
            position: sticky; top: 10px; z-index: 100; box-shadow: 0 4px 10px rgba(0,0,0,0.05);
        }
        .control-group { display: flex; flex-direction: column; gap: 8px; flex: 1; min-width: 200px; }
        .control-input { padding: 10px; border: 1px solid #ccc; border-radius: 4px; font-size: 16px; }
        
        .gene-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 20px; }
        .gene-card { 
            background: white; border: 1px solid #eee; border-radius: 8px; padding: 20px; 
            text-decoration: none; color: inherit; transition: transform 0.2s, box-shadow 0.2s;
            display: flex; flex-direction: column; justify-content: space-between;
        }
        .gene-card:hover { transform: translateY(-3px); box-shadow: 0 10px 20px rgba(0,0,0,0.08); border-color: #3498db; }
        .gene-symbol { font-size: 1.4em; font-weight: bold; color: #2c3e50; margin-bottom: 5px; }
        .gene-name { font-size: 0.85em; color: #7f8c8d; margin-bottom: 15px; height: 3em; overflow: hidden; }
        .gene-stats { border-top: 1px solid #f0f0f0; padding-top: 10px; font-size: 0.9em; display: flex; justify-content: space-between; align-items: center; }
        .p-badge { background: #f39c12; color: white; padding: 2px 8px; border-radius: 12px; font-weight: bold; }
        .hit-badge { background: #27ae60; }
        
        .hidden { display: none; }
        #no-results { text-align: center; padding: 40px; color: #7f8c8d; font-size: 1.2em; }
    </style>
</head>
<body>

<header>
    <h1>REPLACE_TITLE</h1>
    <p>Exploring the regulatory machinery of human gene expression</p>
</header>

<div class="container">
    <div class="intro-card">
        <h2>Welcome to the Regulatory Dashboard</h2>
        <p>This project explores the "switches" (enhancers and promoters) that control how genes are involved in disease. 
        Instead of just looking at statistical associations, we are looking at the <strong>physical machinery</strong>: 
        specific binding sites and the transcription factors (proteins) that control them.</p>
        <p style="font-size: 0.9em; color: #666;"><em>Search for families of proteins (like "SOX" or "IRF") and set significance thresholds to identify candidate regulatory mechanisms across the entire study.</em></p>
    </div>

    <div class="controls">
        <div class="control-group">
            <label><strong>1. Filter by TF Family (e.g. SOX, IRF)</strong></label>
            <input type="text" id="tf-search" class="control-input" placeholder="Type a TF name..." oninput="refreshGrid()">
        </div>
        <div class="control-group">
            <label><strong>2. Min Significance -log10(P)</strong></label>
            <input type="number" id="p-threshold" class="control-input" value="0" step="0.1" oninput="refreshGrid()">
        </div>
        <div class="control-group" style="flex: 0; min-width: 150px;">
            <label><input type="checkbox" id="require-hit" onchange="refreshGrid()"> Significant Only</label>
        </div>
    </div>

    <div id="gene-grid" class="gene-grid"></div>
    <div id="no-results" class="hidden">No genes match your current filters.</div>
</div>

<script src="index_data.js"></script>
<script>
    function refreshGrid() {
        const grid = document.getElementById('gene-grid');
        const noResults = document.getElementById('no-results');
        const tfSearch = document.getElementById('tf-search').value.toLowerCase().trim();
        const tfFilters = tfSearch.split(',').map(s => s.trim()).filter(s => s !== "");
        const threshold = parseFloat(document.getElementById('p-threshold').value) || 0;
        const requireHit = document.getElementById('require-hit').checked;

        grid.innerHTML = '';
        let count = 0;

        for (const [symbol, data] of Object.entries(GENE_INDEX)) {
            let matchesTF = tfFilters.length === 0;
            let maxPForFilteredTFs = 0;

            if (tfFilters.length > 0) {
                for (const [tfName, pVal] of Object.entries(data.tf_map)) {
                    if (tfFilters.some(f => tfName.toLowerCase().includes(f))) {
                        matchesTF = true;
                        maxPForFilteredTFs = Math.max(maxPForFilteredTFs, pVal);
                    }
                }
            } else {
                matchesTF = true;
                maxPForFilteredTFs = data.max_p;
            }

            const meetsThreshold = maxPForFilteredTFs >= threshold;
            const meetsHitRequirement = !requireHit || maxPForFilteredTFs >= threshold;

            if (matchesTF && meetsThreshold && meetsHitRequirement) {
                count++;
                const card = document.createElement('a');
                card.className = 'gene-card';
                
                const params = new URLSearchParams();
                if (tfSearch) params.set('tf', tfSearch);
                if (threshold > 0) params.set('min_log10p', threshold);
                if (requireHit) params.set('hits_only', '1');
                
                card.href = symbol + ".html?" + params.toString();
                
                const pClass = maxPForFilteredTFs >= 7.301 ? 'p-badge hit-badge' : 'p-badge';
                
                card.innerHTML = '<div><div class="gene-symbol">' + symbol + '</div>' +
                                 '<div class="gene-name">' + data.name + '</div></div>' +
                                 '<div class="gene-stats"><span style="color: #95a5a6; font-size: 0.8em;">Best match:</span>' +
                                 '<span class="' + pClass + '">' + maxPForFilteredTFs.toFixed(2) + '</span></div>';
                grid.appendChild(card);
            }
        }

        noResults.className = count === 0 ? '' : 'hidden';
    }

    window.onload = () => {
        const params = new URLSearchParams(window.location.search);
        if (params.has('tf')) document.getElementById('tf-search').value = params.get('tf');
        if (params.has('min_log10p')) document.getElementById('p-threshold').value = params.get('min_log10p');
        if (params.has('hits_only')) document.getElementById('require-hit').checked = true;
        
        refreshGrid();
    };
</script>

</body>
</html>
"""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_template.replace("REPLACE_TITLE", html.escape(title)))

def main():
    parser = argparse.ArgumentParser(description="Generate a TF mechanism dashboard.")
    parser.add_argument("-d", "--dir", required=True, help="Directory containing .csv files.")
    parser.add_argument("-o", "--output", default="dashboard.html", help="Name of the dashboard HTML file.")
    parser.add_argument("-t", "--title", default="Mechanism Explorer", help="Dashboard title.")
    args = parser.parse_args()

    if not os.path.exists(args.dir):
        print(f"Error: Directory {args.dir} not found.")
        return

    print("Generating TF index data...")
    gene_index = generate_index_data(args.dir)
    
    js_path = os.path.join(args.dir, "index_data.js")
    with open(js_path, 'w', encoding='utf-8') as f:
        f.write("const GENE_INDEX = ")
        json.dump(gene_index, f, indent=2)
        f.write(";")
    
    html_path = os.path.join(args.dir, args.output)
    write_dashboard_html(html_path, args.title)
    
    print(f"\nDashboard generated successfully!")
    print(f"  Data: {js_path}")
    print(f"  UI:   {html_path}")
    print(f"Indexed {len(gene_index)} genes.")

if __name__ == "__main__":
    main()
