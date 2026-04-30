# download list of bulk ptgrxml files from USPTO

year=$(date +%Y)
month=$(date +%m)
day=$(date +%d)
echo -n "Downloading bulk ptgrxml data ..."
curl -X GET \
"https://api.uspto.gov/api/v1/datasets/products/ptgrxml?fileDataFromDate=1900-01-1&fileDataToDate=$year-$month-$day&includeFiles=true" \
-H 'Accept: application/json' \
-H 'Content-Type: application/json' \
-H "x-api-key: ${USPTO_API_KEY:?Set USPTO_API_KEY before running this script}" \
-o data/bulk_ptgrxml.json
# preffity
jq . data/bulk_ptgrxml.json > data/tmp.json; mv data/tmp.json data/bulk_ptgrxml.json
# extract URIs
jq -r '.bulkDataProductBag.[].productFileBag.fileDataBag[].fileDownloadURI' data/bulk_ptgrxml.json > data/bulk_uris_ptgrxml.csv
echo ". done"

# from data/bulk_uris_ptgrxml.csv remove duplicates if a revision exists, as revisions **replace** previous versions
# example:
#   https://api.uspto.gov/api/v1/datasets/products/files/PTGRXML/2024/ipg240213_r1.zip
#   https://api.uspto.gov/api/v1/datasets/products/files/PTGRXML/2024/ipg240213.zip
# should be replaced by:
#   https://api.uspto.gov/api/v1/datasets/products/files/PTGRXML/2024/ipg240213_r1.zip

cp data/bulk_uris_ptgrxml.csv data/tmp_bulk_uris_ptgrxml.csv
for line in $(cat data/bulk_uris_ptgrxml.csv); do
    if [[ $line == *_r1.zip ]]; then
        # extract the ipg number from https://api.uspto.gov/api/v1/datasets/products/files/PTGRXML/2024/ipg240213_r1.zip
        ipg=$(echo $line | cut -d'/' -f11)
        ipg=$(basename -s "_r1.zip" $ipg)
        # remove line from data/bulk_uris_ptgrxml.csv
        sed -i '' "/$ipg\.zip/d" data/tmp_bulk_uris_ptgrxml.csv  # TODO: remove the '' when on a linux system
    fi
done
if [ -f data/tmp_bulk_uris_ptgrxml.csv ]; then
    mv data/tmp_bulk_uris_ptgrxml.csv data/bulk_uris_ptgrxml.csv
fi

# deal with _r2
cp data/bulk_uris_ptgrxml.csv data/tmp_bulk_uris_ptgrxml.csv
for line in $(cat data/bulk_uris_ptgrxml.csv); do
    if [[ $line == *_r2.zip ]]; then
        # extract the ipg number from https://api.uspto.gov/api/v1/datasets/products/files/APPXML/2024/ipa240213_r2.zip
        ipa=$(echo $line | cut -d'/' -f11)
        ipa=$(basename $ipa)
        # remove line from data/bulk_uris_ptgrxml.csv
        sed -i '' "/$ipa/d" data/tmp_bulk_uris_ptgrxml.csv  # TODO: remove the '' when on a linux system
    fi
done
if [ -f data/tmp_bulk_uris_ptgrxml.csv ]; then
    mv data/tmp_bulk_uris_ptgrxml.csv data/bulk_uris_ptgrxml.csv
fi

# delete any lines that don't end in .zip
sed -i '' '/\.zip$/!d' data/bulk_uris_ptgrxml.csv  # TODO: remove the '' when on a linux system

# Set the number of jobs to run in parallel
JOBS=4

export API_KEY="${USPTO_API_KEY:?Set USPTO_API_KEY before running this script}"

process_uri() {
    uri="$1"
    basename=$(basename "$uri" ".zip")
    basename=$(basename $basename "_r1")  # remove revision if needed

    # if file results/filtered/$basename.json doesn't exist or $basename.json is not in data/processed_ptgrxml.csv
    if ! grep -q "$basename" data/processed_ptgrxml.csv; then
        curl -L -X GET \
            "$uri" \
            -H "Accept: application/xml" \
            -H "Content-Type: application/xml" \
            -H "x-api-key: $API_KEY" \
            -o "results/bulk_ptgrxml/$basename.zip"
        echo "${basename},$(date +%Y-%m-%d)" >> data/processed_ptgrxml.csv
    fi
}

export -f process_uri

echo "Downloading PTGRXML files..."
cat data/bulk_uris_ptgrxml.csv | parallel -j $JOBS process_uri
echo "Done"
