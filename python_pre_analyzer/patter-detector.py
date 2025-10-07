import os
import csv

def analyze_csv_files(input_dir, summary_file="patterns_summary.csv"):
    results = {}

    for filename in os.listdir(input_dir):
        if not filename.lower().endswith(".csv"):
            continue

        filepath = os.path.join(input_dir, filename)
        with open(filepath, "r") as f:
            reader = csv.reader(f)
            rows = [row for row in reader if row]

        if not rows:
            continue

        # Normalize rows (strip spaces, uppercase hex)
        rows = [[val.strip().upper() for val in row] for row in rows]

        # Candidate triplets from the first row
        triplet_candidates = set()
        first_row = rows[0]
        for i in range(len(first_row) - 2):
            triplet_candidates.add((tuple(first_row[i:i+3]), i))

        # Check which triplets exist in *all rows at same index*
        common_triplets = []
        for vals, idx in triplet_candidates:
            if all(idx + 2 < len(row) and tuple(row[idx:idx+3]) == vals for row in rows[1:]):
                common_triplets.append((idx, vals))

        if common_triplets:
            results[filename] = common_triplets

    # Write summary CSV
    if results:
        with open(os.path.join(input_dir, summary_file), "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["File", "Index", "Pattern"])
            for fname, triplets in results.items():
                for idx, vals in triplets:
                    writer.writerow([fname, idx, " ".join(vals)])

    return results


if __name__ == "__main__":
    input_dir = "output_groups"
    patterns = analyze_csv_files(input_dir)

    if not patterns:
        print("No repeating triplets found in any file.")
    else:
        for fname, triplets in patterns.items():
            print(f"\nFile: {fname}")
            for idx, vals in triplets:
                print(f"  Pattern at index {idx}: {vals}")

        print(f"\nSummary written to {os.path.join(input_dir, 'patterns_summary.csv')}")
