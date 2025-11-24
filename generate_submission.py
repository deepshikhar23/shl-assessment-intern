import csv
import pandas as pd
import os
from rag_engine import get_engine

def generate():
    print("Loading Engine (this might take a moment)...")
    engine = get_engine()
    
    # Check if test_set.csv exists
    if not os.path.exists("test_set.csv"):
        print("ERROR: 'test_set.csv' not found!") 
        print("Please create 'test_set.csv' with the queries from your Excel sheet.")
        return

    # Read Test Set
    try:
        df = pd.read_csv("test_set.csv")
    except:
        # Fallback if file has no header
        df = pd.read_csv("test_set.csv", header=None, names=["Query"])
    
    # Ensure we have a Query column
    if 'Query' not in df.columns:
        # Assume first column is the query
        df.rename(columns={df.columns[0]: 'Query'}, inplace=True)

    queries = df['Query'].dropna().unique().tolist()
    output_rows = []

    print(f"Processing {len(queries)} queries...")

    for q in queries:
        print(f"Running Query: {q}")
        results = engine.recommend(q, top_k=5)
        for r in results:
            output_rows.append({
                "Query": q,
                "Assessment_url": r['url']
            })

    # Save
    with open("submission.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Query", "Assessment_url"])
        writer.writeheader()
        writer.writerows(output_rows)
    
    print("SUCCESS! submission.csv created.")

if __name__ == "__main__":
    generate()