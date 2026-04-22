import csv
import json
import sys
import os

HEADERS = [
    "timestamp", "title", "seller_name", "brand", "description", "initial_price", 
    "final_price", "currency", "availability", "reviews_count", "categories", 
    "asin", "buybox_seller", "number_of_sellers", "root_bs_rank", "answered_questions", 
    "domain", "images_count", "url", "video_count", "image_url", "item_weight", 
    "rating", "product_dimensions", "seller_id", "date_first_available", "discount", 
    "model_number", "manufacturer", "department", "plus_content", "upc", "video", 
    "top_review", "variations", "delivery", "features", "format", "buybox_prices", 
    "parent_asin", "input_asin", "ingredients", "origin_url", "bought_past_month", 
    "is_available", "root_bs_category", "bs_category", "bs_rank", "badge", 
    "subcategory_rank", "amazon_choice", "images", "product_details", 
    "prices_breakdown", "country_of_origin"
]

def append_rows_from_file(json_file_path):
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data_list = json.load(f)
            
        # Ensure input is a list of dicts
        if isinstance(data_list, dict):
            data_list = [data_list]
            
    except Exception as e:
        print(f"Error reading/parsing JSON file: {e}")
        sys.exit(1)

    csv_file_path = r"C:\Users\Dell\Desktop\gusto\product_database.csv"
    file_exists = os.path.isfile(csv_file_path) and os.path.getsize(csv_file_path) > 0
    
    try:
        with open(csv_file_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=HEADERS)
            
            # If file doesn't exist or is empty, write header. 
            # Note: The create_db.py should have already created it with headers.
            if not file_exists:
                writer.writeheader()
            
            for data in data_list:
                # Ensure only valid keys are written, or handle missing keys with defaults
                row = {key: data.get(key, "") for key in HEADERS}
                writer.writerow(row)
        
        print(f"Successfully appended {len(data_list)} rows.")
        
    except Exception as e:
        print(f"Error writing to CSV: {e}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python append_product.py <path_to_json_file>")
        sys.exit(1)
    
    json_path = sys.argv[1]
    append_rows_from_file(json_path)
