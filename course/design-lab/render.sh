#!/bin/sh
# usage: render.sh <pdf> <png>  — PDF page 1 to PNG
../../backend/.venv/Scripts/python -c "
import sys,pypdfium2 as p
d=p.PdfDocument(sys.argv[1]); print('pages',len(d)); d[0].render(scale=2).to_pil().save(sys.argv[2])" "$1" "$2"
