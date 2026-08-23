#!/usr/bin/env bash

set -euo pipefail

#
# S&P 500 Company CSV Processor
#
# Usage:
#   ./shell/s_and_p_500.sh "CSV_URL"
#
# Example:
#   ./shell/s_and_p_500.sh \
#     "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
#

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <csv-url>" >&2
    exit 1
fi

CSV_URL="$1"

TMP_FILE="$(mktemp)"

cleanup() {
    rm -f "$TMP_FILE"
}

trap cleanup EXIT


echo "Downloading CSV..." >&2

if ! curl \
    --fail \
    --silent \
    --show-error \
    --location \
    --max-time 30 \
    "$CSV_URL" \
    -o "$TMP_FILE"; then

    echo "Error: Failed to download CSV." >&2
    exit 1
fi


if [[ ! -s "$TMP_FILE" ]]; then
    echo "Error: Downloaded CSV is empty." >&2
    exit 1
fi


awk '
BEGIN {
    FS = ","
    OFS = " | "
}

#
# Function to remove surrounding quotes.
#
function clean(value) {
    gsub(/^"|"$/, "", value)
    return value
}

#
# Header row.
#
NR == 1 {

    for (i = 1; i <= NF; i++) {

        header = clean($i)

        if (header == "Security") {
            company_col = i
        }

        else if (header == "Company Name") {
            company_col = i
        }

        else if (header == "Headquarters Location") {
            location_col = i
        }

        else if (header == "Location") {
            location_col = i
        }

        else if (header == "Founded") {
            founded_col = i
        }
    }

    if (!company_col) {
        print "Error: Company name column not found." > "/dev/stderr"
        exit 2
    }

    if (!location_col) {
        print "Error: Location column not found." > "/dev/stderr"
        exit 2
    }

    if (!founded_col) {
        print "Error: Founded column not found." > "/dev/stderr"
        exit 2
    }

    next
}

#
# Data rows.
#
{
    company = clean($company_col)
    location = clean($location_col)
    founded = clean($founded_col)

    #
    # Extract the first 4-digit year.
    #
    year = founded

    if (match(founded, /[0-9][0-9][0-9][0-9]/)) {
        year = substr(founded, RSTART, 4)
    }

    #
    # Skip rows without a usable founded year.
    #
    if (year !~ /^[0-9][0-9][0-9][0-9]$/) {
        next
    }

    print year, company, location
}
' "$TMP_FILE" |
sort -t '|' -k1,1n -k2,2 |
awk '
BEGIN {
    FS = " | "
    OFS = " | "
}

{
    #
    # First field is sorting year.
    #
    year = $1

    #
    # Company and location.
    #
    company = $2
    location = $3

    #
    # Print without sorting year.
    #
    print company, location, year
}
'