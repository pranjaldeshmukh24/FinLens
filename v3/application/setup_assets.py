"""Copy installed browser dependencies into local application assets."""
from pathlib import Path
from shutil import copy2
p=Path(__file__).parent
for source,target in [
 ('pdfjs-dist/build/pdf.min.mjs','pdf.min.mjs'),
 ('pdfjs-dist/build/pdf.worker.min.mjs','pdf.worker.min.mjs'),
 ('@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2','manrope.woff2'),
 ('@fontsource-variable/newsreader/files/newsreader-latin-wght-normal.woff2','newsreader.woff2')]:
 copy2(p/'node_modules'/source,p/'web'/target)
