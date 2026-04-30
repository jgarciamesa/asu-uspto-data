#!/bin/bash

# Download, unzip, and filter PTGRXML and APPXML files

#module load mamba/latest
#source activate patent-analysis

## APPXML

### Download
bash src/scripts/download_appxml_all.sh

### Unzip
echo "Unzipping APPXML files..."
for file in results/bulk_appxml/*.zip; do
    unzip -q "$file" -d results/bulk_appxml_unzip
done
echo "Done"

### Filter
echo "Filtering APPXML files..."
for file in results/bulk_appxml_unzip/*.xml; do
    python -m src.parsers.app_xmlparser.cli "$file" -o "results/asu_app/"
done
echo "Done"

### Clean
echo "Cleaning up APPXML ZIP and XML files..."
rm results/bulk_appxml/*.zip
rm results/bulk_appxml_unzip/*.xml
echo "Done"

## PTGRXML

### Download
bash src/scripts/download_ptgrxml_all.sh

### Unzip
echo "Unzipping PTGRXML files..."
for file in results/bulk_ptgrxml/*.zip; do
    unzip -q "$file" -d results/bulk_ptgrxml_unzip
done
echo "Done"

### Filter
echo "Filtering PTGRXML files..."
for file in results/bulk_ptgrxml_unzip/*.xml; do
    python -m src.parsers.ptgr_xmlparser.cli "$file" -o "results/asu_ptgrxml/"
done
echo "Done"

### Clean
echo "Cleaning up PTGRXML ZIP and XML files..."
rm results/bulk_ptgrxml/*.zip
rm results/bulk_ptgrxml_unzip/*.xml
echo "Done"

