import os
import sys
import subprocess

def create_index(directory):
    """Creates an index.html file with links to all HTML and JS files in the directory."""
    index_path = os.path.join(directory, 'index.html')
    # Include HTML and JS files
    files = [
        f for f in os.listdir(directory) 
        if (f.lower().endswith('.html') or f.lower().endswith('.js')) 
        and f != 'index.html' and os.path.isfile(os.path.join(directory, f))
    ]
    files.sort()

    title = os.path.basename(os.path.abspath(directory))
    
    with open(index_path, 'w') as f:
        f.write("<!DOCTYPE html>\n")
        f.write("<html>\n")
        f.write("<head>\n")
        f.write("  <meta charset='UTF-8'>\n")
        f.write(f"  <title>Index of {title}</title>\n")
        f.write("  <style>body { font-family: sans-serif; padding: 20px; } li { margin: 5px 0; } .dashboard-link { display: inline-block; background: #2c3e50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; margin-bottom: 20px; font-weight: bold; }</style>\n")
        f.write("</head>\n")
        f.write("<body>\n")
        f.write(f"  <h1>Index of {title}</h1>\n")
        
        # Add prominent link to the interactive dashboard if it exists
        if os.path.exists(os.path.join(directory, 'dashboard.html')):
            f.write('  <a href="dashboard.html" class="dashboard-link">Open Interactive Dashboard</a>\n')
            
        f.write("  <ul>\n")
        for file in files:
            f.write(f'    <li><a href="{file}">{file}</a></li>\n')
        f.write("  </ul>\n")
        f.write("</body>\n")
        f.write("</html>\n")
    print(f"Successfully created index: {index_path}")

def sync_directory(src, dst):
    """Syncs the source directory to the destination using rsync."""
    print(f"Syncing {src} to {dst}...")
    # Ensure source path ends with / for rsync to copy contents, not the directory itself
    src_sync = os.path.join(src, '')
    dst_sync = os.path.join(dst, '')
    
    if not os.path.exists(dst):
        os.makedirs(dst, exist_ok=True)

    try:
        # Only sync .html and .js files, exclude everything else
        subprocess.run([
            'rsync', '-avz', '--delete',
            '--include=*.html',
            '--include=*.js',
            '--exclude=*',
            src_sync, dst_sync
        ], check=True)
        print("Sync completed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error during sync: {e}", file=sys.stderr)
    except FileNotFoundError:
        print("Error: 'rsync' command not found. Please install rsync.", file=sys.stderr)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python index_and_sync.py <directory> [destination_directory]")
        sys.exit(1)

    source_dir = sys.argv[1]
    if not os.path.isdir(source_dir):
        print(f"Error: '{source_dir}' is not a valid directory.")
        sys.exit(1)

    create_index(source_dir)

    if len(sys.argv) > 2:
        dest_dir = sys.argv[2]
        sync_directory(source_dir, dest_dir)
