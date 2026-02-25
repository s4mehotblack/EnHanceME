import os
import argparse
import re
from ui_core import ReportEngine

def fix_html_content(content):
    # 1. Ensure UTF-8 Meta tag
    if '<meta charset="UTF-8">' not in content and '<meta charset=\'UTF-8\'>' not in content:
        content = content.replace('<head>', "<head>\n<meta charset='UTF-8'>")

    # 2. Sync CSS from ui_core
    new_css = f"<style>{ReportEngine.get_css()}</style>"
    content = re.sub(r"<style>.*?</style>", new_css.replace("\\", "\\\\"), content, flags=re.DOTALL)
    
    # 3. Sync JS from ui_core
    new_js = f"<script>{ReportEngine.get_js()}</script>"
    content = re.sub(r"<script>.*?</script>", new_js.replace("\\", "\\\\"), content, flags=re.DOTALL)

    # 4. Clean up OLD threshold metadata (we now use the interactive one)
    content = re.sub(r"<p><strong>Significance Threshold:.*?P\) &ge;.*?</strong>.*?</p>", "", content)
    # Handle variations of the label
    content = re.sub(r"<p><strong>Threshold:</strong>.*?</p>", "", content)

    # 5. Sync Filters Section
    has_gwas = "data-log10p" in content
    gwas_threshold = 7.301
    m = re.search(r"id='gwas-threshold'.*?value='([\d\.]+)'", content)
    if m: gwas_threshold = m.group(1)

    filters_html = "<div class='filters'>\n"
    if has_gwas:
        filters_html += f"<div class='filter-group'><label>Significance Threshold: -log10(P) &ge;</label>"
        filters_html += f"<input type='number' id='gwas-threshold' class='filter-input' value='{gwas_threshold}' step='0.1' oninput='filterTable()'></div>\n"
        filters_html += f"<div class='filter-group'><label><input type='checkbox' id='show-only-hits' onchange='filterTable()'> Show hits only</label></div>\n"
    filters_html += "<div class='filter-group'><label>Filter by TF:</label>"
    filters_html += "<input type='text' id='tf-filter' class='filter-input' placeholder='e.g. SOX6' oninput='filterTable()'></div>\n"
    filters_html += "</div>"

    # CRITICAL: Clean up ALL existing filter-related divs to avoid duplicates
    content = re.sub(r"<div class='filters'>.*?</div>", "", content, flags=re.DOTALL)
    content = re.sub(r"<div class='filter-group'>.*?</div>", "", content, flags=re.DOTALL)

    # Inject fresh filters before the first gene-section
    content = content.replace("<div class='gene-section'", filters_html + "\n<div class='gene-section'")

    # 6. Final cleanup of symbols and structure
    replacements = {'â‡': '&#8597;', 'â€¦': '&hellip;', '\u21D5': '&#8597;'}
    for old, new in replacements.items():
        content = content.replace(old, new)

    if '</html>' in content:
        content = content.split('</html>')[0] + '</html>'

    return content

def process_path(path):
    if os.path.isfile(path):
        files = [path]
    elif os.path.isdir(path):
        files = sorted([os.path.join(path, f) for f in os.listdir(path) if f.endswith('.html') and "_annotated" not in f])
    else:
        print(f"Error: {path} is not a valid path.")
        return

    print(f"Syncing {len(files)} files with ReportEngine...")
    for file_path in files:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            if "ReportEngine" in content or "sortTable" in content:
                fixed_content = fix_html_content(content)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(fixed_content)
                print(f"  Synced: {os.path.basename(file_path)}")
        except Exception as e:
            print(f"  Failed to process {file_path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Sync existing HTML reports with the latest ReportEngine logic.")
    parser.add_argument("path", help="Path to an HTML file or a directory.")
    args = parser.parse_args()
    process_path(args.path)

if __name__ == "__main__":
    main()
