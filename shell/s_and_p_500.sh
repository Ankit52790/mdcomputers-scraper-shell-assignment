#!/bin/bash

URL="https://raw.githubusercontent.com/datasets/s-and-p-500-companies/refs/heads/main/data/constituents.csv"

curl -s "$URL" |
awk -F',' '
BEGIN {
    OFS=" | "
}
NR==1 {
    for (i=1; i<=NF; i++) {
        if ($i == "Security") company=i
        if ($i == "Headquarters Location") location=i
        if ($i == "Founded") founded=i
    }
    next
}
{
    # Remove surrounding quotes
    gsub(/^"|"$/, "", $company)
    gsub(/^"|"$/, "", $location)
    gsub(/^"|"$/, "", $founded)

    # Only process rows having a valid founding year
    if ($founded ~ /^[0-9]{4}$/) {
        print $founded, $company, $location
    }
}' |
sort -n -k1,1 |
awk -F' \\| ' '
BEGIN {
    OFS=" | "
}
{
    print $2, $3, $1
}'