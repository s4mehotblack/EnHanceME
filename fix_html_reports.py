import os
import argparse
import re

def fix_html_content(content):
    # 1. Ensure UTF-8 Meta tag is present
    if '<meta charset="UTF-8">' not in content:
        content = content.replace('<head>', '<head>\n<meta charset="UTF-8">')

    # 2. Modernize the CSS for sorting indicators
    css_fix = """
th.sortable { cursor: pointer; position: relative; padding-right: 25px !important; }
th.sortable:after { content: ' \\21D5'; position: absolute; right: 8px; opacity: 0.3; }
th.sorted-asc:after { content: ' \\2191'; opacity: 1; color: #3498db; }
th.sorted-desc:after { content: ' \\2193'; opacity: 1; color: #3498db; }
th.sortable:hover { background-color: #eef; }
"""
    if "th.sortable" in content:
        content = re.sub(r"th\.sortable.*?\}", css_fix.replace("\\", "\\\\"), content, flags=re.DOTALL)
    
    # 3. Inject the New STATE-AWARE Sorting Script
    new_script = """
<script>
function sortTable(n) {
  const table = document.querySelector('table');
  const tbody = table.tBodies[0];
  const rows = Array.from(tbody.rows);
  const header = table.rows[0].cells[n];
  const isCurrentlyAsc = header.classList.contains('sorted-asc');
  
  // Reset all headers
  Array.from(table.rows[0].cells).forEach(th => {
    if(th.classList.contains('sortable')) th.classList.remove('sorted-asc', 'sorted-desc');
  });
  
  rows.sort((a, b) => {
    let x = a.cells[n].innerText.trim();
    let y = b.cells[n].innerText.trim();
    
    if (x === y) return 0;
    
    // Check if both are numeric for mathematical sorting
    const xNum = parseFloat(x);
    const yNum = parseFloat(y);
    const isXNum = !isNaN(xNum) && /^-?\\d*\\.?\\d+$/.test(x);
    const isYNum = !isNaN(yNum) && /^-?\\d*\\.?\\d+$/.test(y);
    
    let cmp;
    if (isXNum && isYNum) {
      cmp = xNum - yNum;
    } else {
      // Standard string sort for everything else (Elite, GWAS Hit, Location, etc.)
      cmp = x.localeCompare(y, undefined, {numeric: true});
    }
    
    // If it was ASC, we now want DESC (reverse the result)
    return isCurrentlyAsc ? -cmp : cmp;
  });
  
  // Toggle the class for the next click
  header.classList.add(isCurrentlyAsc ? 'sorted-desc' : 'sorted-asc');
  rows.forEach(row => tbody.appendChild(row));
}
</script>
"""
    if "function sortTable" in content:
        content = re.sub(r"<script>.*?function sortTable.*?<\/script>", new_script.replace("\\", "\\\\"), content, flags=re.DOTALL)
    elif "</head>" in content:
        content = content.replace("</head>", new_script + "\n</head>")

    # 4. Clean up mojibake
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
        files = sorted([os.path.join(path, f) for f in os.listdir(path) if f.endswith('.html')])
    else:
        print(f"Error: {path} is not a valid file or directory.")
        return

    print(f"Processing {len(files)} files...")
    for file_path in files:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            fixed_content = fix_html_content(content)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_content)
            print(f"  Upgraded: {os.path.basename(file_path)}")
        except Exception as e:
            print(f"  Failed to process {file_path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Enhance GeneHancer HTML reports with improved sorting and encoding.")
    parser.add_argument("path", help="Path to an HTML file or a directory.")
    args = parser.parse_args()
    process_path(args.path)

if __name__ == "__main__":
    main()
