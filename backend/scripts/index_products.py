
import os
import pandas as pd
import numpy as np
import pickle
import json
import faiss
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
import re
import shutil

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "datasets.csv")
MODELS_DIR = os.path.join(BASE_DIR, "models", "content_based")
CONFIG_PATH = os.path.join(MODELS_DIR, "config.json")

# Ensure models dir exists
os.makedirs(MODELS_DIR, exist_ok=True)

def clean_text(text):
    if not isinstance(text, str):
        return ""
    return re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower()).strip()

def main():
    print(f"Loading data from {DATA_PATH}...")
    try:
        df = pd.read_csv(DATA_PATH)
    except FileNotFoundError:
        print("datasets.csv not found. Please run generate_dataset.py first.")
        return

    # Basic Cleaning
    df['prod_name'] = df['title'].fillna("")
    df['product_type_name'] = df['department'].fillna("General")
    df['colour_group_name'] = "" # Not in dataset, placeholder
    df['article_id'] = df['asin'].fillna(method='ffill') # Use ASIN as ID

    print(f"Loaded {len(df)} products.")

    # 1. Product Metadata
    print("Saving metadata...")
    df.to_pickle(os.path.join(MODELS_DIR, "products_metadata.pkl"))

    # 2. BM25
    print("Training BM25...")
    corpus = [clean_text(f"{row['prod_name']} {row['description']}").split() for _, row in df.iterrows()]
    bm25 = BM25Okapi(corpus)
    with open(os.path.join(MODELS_DIR, "bm25_model.pkl"), "wb") as f:
        pickle.dump(bm25, f)

    # 3. SBERT & Embeddings
    print("Generating SBERT embeddings (this may take a while)...")
    model_name = "all-MiniLM-L6-v2"
    model = SentenceTransformer(model_name)
    
    # Save config
    with open(CONFIG_PATH, "w") as f:
        json.dump({"sbert_model_name": model_name}, f)

    sentences = (df['prod_name'] + " " + df['description'].fillna("")).tolist()
    embeddings = model.encode(sentences, show_progress_bar=True)
    
    np.save(os.path.join(MODELS_DIR, "sbert_embeddings.npy"), embeddings)

    # 4. FAISS Index
    print("Building FAISS index...")
    d = embeddings.shape[1]
    index = faiss.IndexFlatL2(d)
    faiss.normalize_L2(embeddings)
    index.add(embeddings)
    faiss.write_index(index, os.path.join(MODELS_DIR, "faiss_index.bin"))

    print("✅ All models generated successfully!")

if __name__ == "__main__":
    main()
