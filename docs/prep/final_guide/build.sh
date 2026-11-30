#!/bin/bash
# Build the guide: concatenate the sections, give tables a repeating header, print to PDF with Chrome.
set -e
cd "$(dirname "$0")"
cat src/00_head.html src/01_front.html src/02_A.html src/03_B.html src/04_C1.html src/05_C2.html src/06_C3.html src/07_C4.html src/08_D.html > guide.html
python3 - <<'PY'
import re
src = open('guide.html').read()
def fix(m):
    t = m.group(0)
    mm = re.match(r'(<table[^>]*>)\s*(<tr>\s*<th.*?</tr>)(.*)(</table>)$', t, re.S)
    return t if not mm else mm.group(1) + '<thead>' + mm.group(2) + '</thead><tbody>' + mm.group(3) + '</tbody>' + mm.group(4)
open('guide.html', 'w').write(re.sub(r'<table[^>]*>.*?</table>', fix, src, flags=re.S))
PY
google-chrome --headless=new --disable-gpu --no-pdf-header-footer --generate-pdf-document-outline --virtual-time-budget=5000 --print-to-pdf=../Final_guide.pdf "file://$PWD/guide.html" 2>/dev/null
pdfinfo ../Final_guide.pdf | grep Pages
