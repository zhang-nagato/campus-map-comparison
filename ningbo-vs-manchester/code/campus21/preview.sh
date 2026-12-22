set -e
$1 testmap.py 
pdftoppm -r 78 -y 200 -H 910 -f 1 -l 1 -singlefile -png tmp/pdfs/map.pdf basetest
pdftoppm -r 78 -y 245 -H 446 -f 2 -l 2 -singlefile -png tmp/pdfs/map.pdf auxtest
