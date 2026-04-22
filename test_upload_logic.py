import pandas as pd
import io
import json

def test_processing():
    print("Reading datasets.csv...")
    try:
        df = pd.read_csv('datasets.csv')
    except Exception as e:
        print(f"Failed to read CSV: {e}")
        return

    # Normalize columns
    df.columns = [str(c).lower().strip().replace(' ', '_') for c in df.columns]
    print(f"Columns: {df.columns.tolist()}")

    # Simulate mapping 'availability' -> 'quantity'
    if 'availability' in df.columns:
        print("Mapping 'availability' to 'quantity'")
        df.rename(columns={'availability': 'quantity'}, inplace=True)
    
    products_to_upsert = []
    
    for index, row in df.iterrows():
        try:
            # Logic from products.py
            q_val = row.get('quantity', 0)
            try:
                product_quantity = int(q_val)
            except (ValueError, TypeError):
                # Handle "In Stock", "Out of Stock" or other strings
                s_val = str(q_val).lower().strip()
                if s_val == 'in stock':
                    product_quantity = 100 
                elif s_val == 'out of stock':
                    product_quantity = 0
                else:
                    product_quantity = 0
            
            # Print specifically for the first few rows to verify
            if index < 5:
                print(f"Row {index}: Raw '{q_val}' -> Parsed {product_quantity}")

            product_data = {
                "quantity": product_quantity,
                "in_stock": product_quantity > 0
            }
            products_to_upsert.append(product_data)
            
        except Exception as e:
            print(f"Error processing row {index}: {e}")
            break
            
    print(f"Successfully processed {len(products_to_upsert)} rows")

if __name__ == "__main__":
    test_processing()
