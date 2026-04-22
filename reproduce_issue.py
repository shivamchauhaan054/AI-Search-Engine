import pandas as pd
import io
import uuid

def reproduce():
    file_path = r"c:\Users\Dell\Desktop\gusto-dash\data3.csv"
    try:
        df = pd.read_csv(file_path)
        print("Columns:", df.columns.tolist())
        
        # Normalize columns
        normalized_map = {c: str(c).lower().strip().replace(' ', '_') for c in df.columns}
        df.rename(columns=normalized_map, inplace=True)
        
        # Remove duplicates
        df = df.loc[:, ~df.columns.duplicated()]
        print("Normalized Columns:", df.columns.tolist())
        
        # SIMULATE MAPPING COLLISION on a METADATA field
        # 'seller_name' is not in product_fields.
        df['seller_name_dup'] = df['seller_name']
        df.rename(columns={'seller_name_dup': 'seller_name'}, inplace=True)
        
        print("Columns after mapping (collision):", df.columns.tolist())
        
        # ID Generation Logic
        def generate_id(row):
            # Simulation of the logic in products.py
            if 'asin' in row and pd.notna(row['asin']) and str(row['asin']).strip():
                return str(row['asin']).strip()
            if 'upc' in row and pd.notna(row['upc']) and str(row['upc']).strip():
                return str(row['upc']).strip()
            if 'id' in row and pd.notna(row['id']) and str(row['id']).strip():
                return str(row['id']).strip()
            return str(uuid.uuid4())

        print("Generating IDs...")
        df['id'] = df.apply(generate_id, axis=1)
        print("IDs Generated.")
        
        # Metadata logic
        product_fields = {
            "title", "description", "price", "currency", "category",
            "image_url", "vendor", "sku", "tags", "semantic_tags", "id", "merchant_id"
        }
        
        print("Processing rows...")
        for _, row in df.iterrows():
            metadata = {}
            for col in df.columns:
                if col not in product_fields:
                    val = row[col]
                    # This is a likely candidate for the error if duplicates exist?
                    if pd.notna(val):
                        metadata[col] = val
                        
        print("Finished successfully.")
        
    except Exception as e:
        print(f"Caught Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    reproduce()
