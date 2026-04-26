import argparse
import csv
import os

# Allowed categories as per AGENTS.md
CATEGORIES = [
    "Pothole", "Flooding", "Streetlight", "Waste", "Noise", 
    "Road Damage", "Heritage Damage", "Heat Hazard", "Drain Blockage", "Other"
]

# Severity keywords for Urgent priority as per AGENTS.md
SEVERITY_KEYWORDS = [
    "injury", "child", "school", "hospital", "ambulance", 
    "fire", "hazard", "fell", "collapse"
]

def classify_complaint(row: dict) -> dict:
    """
    Classify a single complaint row based on enforcement rules in AGENTS.md.
    """
    description = row.get('description', '').strip()
    desc_lower = description.lower()
    
    # Rule 4: Handle vague/short descriptions or low confidence
    if len(description) < 10:
        return {
            "category": "Other",
            "priority": "Standard",
            "reason": f"The description '{description}' is too short for confident classification.",
            "flag": "NEEDS_REVIEW"
        }

    # Rule 2: Priority must be Urgent if description contains any severity keyword
    priority = "Standard"
    found_severity = [word for word in SEVERITY_KEYWORDS if word in desc_lower]
    if found_severity:
        priority = "Urgent"
    
    # Rule 1 & 5: Determine Category (Keyword-based classification)
    category = "Other"
    flag = ""
    matched_keywords = []

    # Mapping logic for categories
    mapping = {
        "Pothole": ["pothole", "hole in road"],
        "Flooding": ["flood", "waterlogging", "water overflow"],
        "Streetlight": ["streetlight", "street light", "lamp post"],
        "Waste": ["waste", "garbage", "trash", "litter"],
        "Noise": ["noise", "loud", "sound"],
        "Road Damage": ["road damage", "cracked road", "asphalt"],
        "Heritage Damage": ["heritage", "monument", "statue"],
        "Heat Hazard": ["heat", "hot weather", "dehydration"],
        "Drain Blockage": ["drain", "sewage", "clogged"]
    }

    for cat, keywords in mapping.items():
        found_kws = [kw for kw in keywords if kw in desc_lower]
        if found_kws:
            category = cat
            matched_keywords = found_kws
            break

    # Rule 3 & 4: Reason field (one sentence citing specific words) and flag
    if category == "Other":
        flag = "NEEDS_REVIEW"
        reason = f"Complaint categorized as Other because the description '{description[:30]}...' does not match known categories."
    else:
        reason = f"Classified as {category} based on keywords '{', '.join(matched_keywords)}'"
        if priority == "Urgent":
            reason += f" and escalated to Urgent due to safety keywords '{', '.join(found_severity)}'"
        reason += "."

    return {
        "category": category,
        "priority": priority,
        "reason": reason,
        "flag": flag
    }

def batch_classify(input_path: str, output_path: str):
    """
    Read input CSV, classify each row, and write results to CSV.
    Implements error handling for malformed rows as per skills.md.
    """
    results = []
    if not os.path.exists(input_path):
        print(f"Error: Input file {input_path} does not exist.")
        return

    with open(input_path, mode='r', encoding='utf-8') as infile:
        reader = csv.DictReader(infile)
        for row_idx, row in enumerate(reader, 1):
            try:
                # Ensure required fields exist
                if 'description' not in row:
                    print(f"Skipping malformed row {row_idx}: Missing 'description' field.")
                    continue
                
                classified = classify_complaint(row)
                # Merge original row with classification results
                output_row = row.copy()
                output_row.update(classified)
                results.append(output_row)
            except Exception as e:
                print(f"Error processing row {row_idx}: {e}")
                continue

    if results:
        fieldnames = results[0].keys()
        with open(output_path, mode='w', encoding='utf-8', newline='') as outfile:
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        print(f"Successfully processed {len(results)} complaints.")
    else:
        print("No complaints were processed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UC-0A Complaint Classifier")
    parser.add_argument("--input",  required=True, help="Path to input CSV file")
    parser.add_argument("--output", required=True, help="Path to output results CSV file")
    args = parser.parse_args()
    
    batch_classify(args.input, args.output)
    print(f"Done. Results written to {args.output}")
