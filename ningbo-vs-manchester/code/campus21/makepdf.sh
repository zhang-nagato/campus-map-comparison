set -e
$1 atlas.py
pdf="/Users/zhangqiyue/Desktop/room/output/pdf/两校校园平面与功能分区.pdf"
pdfinfo "$pdf" | head -20
pdftoppm -r 68 -png "$pdf" proof
