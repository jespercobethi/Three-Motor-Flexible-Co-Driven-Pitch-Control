from pathlib import Path
import subprocess,sys
BASE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
ROOT=(BASE/'五千字压缩与单栏图表_20261019').resolve()
for j in ('ateee','drive'):
    folder=ROOT/f'qa_{j}';pages=folder/'pages100'
    assert pages.resolve().is_relative_to(ROOT)
    # Only this job's stale QA rasters are removed, never user input files.
    if pages.exists():
        for p in pages.glob('page-*.png'):p.unlink()
    subprocess.run([sys.executable,str(BASE/'tools/render_pdf_qa.py'),str(folder)],check=True)
