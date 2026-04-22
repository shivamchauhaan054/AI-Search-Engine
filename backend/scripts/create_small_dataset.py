import pandas as pd
import shutil
import os

def main():
    if not os.path.exists("datasets.csv"):
        print("datasets.csv not found")
        return

    # Backup
    shutil.copy("datasets.csv", "datasets.csv.bak")
    print("Backed up datasets.csv to datasets.csv.bak")

    # Read and truncate
    df = pd.read_csv("datasets.csv")
    print(f"Original size: {len(df)}")
    
    small_df = df.head(50)
    small_df.to_csv("datasets.csv", index=False)
    print(f"Truncated size: {len(small_df)}")
    print("datasets.csv updated with small subset")

if __name__ == "__main__":
    main()
