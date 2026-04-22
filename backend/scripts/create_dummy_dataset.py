import pandas as pd
import random
import os
from datetime import datetime

def main():
    print("Generating dummy dataset...")
    
    # Define columns
    columns = [
        "timestamp", "title", "seller_name", "brand", "description", "initial_price", "final_price",
        "currency", "availability", "reviews_count", "categories", "asin", "buybox_seller",
        "number_of_sellers", "root_bs_rank", "answered_questions", "domain", "images_count",
        "url", "video_count", "image_url", "item_weight", "rating", "product_dimensions",
        "seller_id", "date_first_available", "discount", "model_number", "manufacturer",
        "department", "plus_content", "upc", "video", "top_review", "variations", "delivery",
        "features", "format", "buybox_prices", "parent_asin", "input_asin", "ingredients",
        "origin_url", "bought_past_month", "is_available", "root_bs_category", "bs_category",
        "bs_rank", "badge", "subcategory_rank", "amazon_choice", "images", "product_details",
        "prices_breakdown", "country_of_origin"
    ]
    
    products = []
    
    categories = {
        "Electronics": ["Laptop", "Smartphone", "Headphones"],
        "Clothing": ["T-Shirt", "Jeans", "Sneakers"],
        "Home": ["Lamp", "Chair", "Blender"]
    }
    
    for i in range(20):
        cat = random.choice(list(categories.keys()))
        sub = random.choice(categories[cat])
        title = f"{sub} Model {i+1}"
        price = round(random.uniform(10, 1000), 2)
        
        product = {col: "" for col in columns}
        product.update({
            "timestamp": datetime.now().isoformat(),
            "title": title,
            "brand": "GenericBrand",
            "description": f"This is a great {sub} with amazing features. Model {i+1} is top of the line.",
            "initial_price": price + 20,
            "final_price": price,
            "currency": "USD",
            "availability": "In Stock",
            "reviews_count": random.randint(10, 500),
            "department": cat,
            "bs_category": sub,
            "rating": round(random.uniform(3.0, 5.0), 1),
            "image_url": f"https://placehold.co/400x400?text={sub}+{i}",
            "asin": f"B000{i:05d}",
            "id": f"B000{i:05d}"
        })
        products.append(product)
        
    df = pd.DataFrame(products)
    df.to_csv("datasets.csv", index=False)
    print(f"Created datasets.csv with {len(df)} rows.")

if __name__ == "__main__":
    main()
