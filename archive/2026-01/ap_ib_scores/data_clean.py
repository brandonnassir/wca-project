import csv

# File paths
input_file = "AP_IB_Assessment_2024.csv"
output_file = "AP_IB_Assessment_2024_Westchester.csv"

# Read and filter the CSV
with open(input_file, "r", newline="", encoding="utf-8") as infile:
    reader = csv.DictReader(infile)
    fieldnames = reader.fieldnames
    
    # Filter rows where COUNTY_NAME is "WESTCHESTER"
    westchester_rows = [row for row in reader if row["COUNTY_NAME"] == "WESTCHESTER"]

# Write the filtered data to a new CSV
with open(output_file, "w", newline="", encoding="utf-8") as outfile:
    writer = csv.DictWriter(outfile, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(westchester_rows)

print(f"Westchester rows: {len(westchester_rows)}")
print(f"Filtered data saved to: {output_file}")
