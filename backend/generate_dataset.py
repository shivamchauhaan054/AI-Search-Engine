import os
import json
import csv
import random
import time
from datetime import datetime, timedelta
from openai import OpenAI
import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o-mini"

# Initialize OpenAI client
if not OPENAI_API_KEY:
    print("Warning: OPENAI_API_KEY not found in environment variables.")
    # Fallback or exit? For now, let client raise error if used
    
client = OpenAI(api_key=OPENAI_API_KEY)

# Category Distribution (Total: 2000 products)
CATEGORY_DISTRIBUTION = {
    "Books & Media": {
        "count": 2,
        "subcategories": ["Novels", "Business Books"]
    },
    "Food & Beverages": {
        "count": 2,
        "subcategories": ["Sweets & Snacks", "Beverages"]
    },
    "Toys & Hobbies": {
        "count": 2,
        "subcategories": ["Board Games", "Outdoor Toys"]
    },
    "PC & Peripherals": {
        "count": 2,
        "subcategories": ["Laptops", "Mice"]
    },
    "Home Appliances & Gadgets": {
        "count": 2,
        "subcategories": ["Kitchen Appliances", "Home Appliances"]
    },
    "Fashion & Beauty": {
        "count": 2,
        "subcategories": ["Clothing", "Shoes"]
    },
    "Home & Kitchen": {
        "count": 2,
        "subcategories": ["Furniture", "Kitchenware"]
    },
    "Sports & Outdoors": {
        "count": 2,
        "subcategories": ["Fitness", "Sporting Goods"]
    },
    "Pet Supplies": {
        "count": 2,
        "subcategories": ["Pet Gear", "Care Supplies"]
    },
    "Healthcare & Hygiene": {
        "count": 2,
        "subcategories": ["Hygiene Products"]
    },
    "Interior & Gardening": {
        "count": 2,
        "subcategories": ["Plants"]
    },
    "Baby & Maternity": {
        "count": 2,
        "subcategories": ["Baby Products"]
    },
    "Automotive & Motorcycle": {
        "count": 2,
        "subcategories": ["Parts & Accessories"]
    },
    "Instruments & Audio": {
        "count": 2,
        "subcategories": ["Musical Instruments"]
    }
}

# CSV Columns from existing dataset
CSV_COLUMNS = [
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

def generate_products_batch(category, subcategory, count=10):
    """Generate a batch of products using OpenAI API"""
    
    prompt = f"""Generate {count} realistic e-commerce products for the category "{category}" and subcategory "{subcategory}".

For each product, create a JSON object with these fields:
- title: Product name (brand + model/variant)
- brand: Brand name
- description: Detailed, SEO-rich description (150-200 words) highlighting features, use cases, and benefits
- initial_price: Original price (USD, 1.00-2000.00)
- final_price: Current price (can be same or lower than initial)
- rating: float between 3.5 and 5.0
- reviews_count: integer between 50 and 5000
- item_weight: Weight with unit (e.g., "25.5 pounds")
- product_dimensions: Dimensions (e.g., "10 x 8 x 5 inches")
- model_number: Realistic model number
- features: Array of 5 key features (strings)
- top_review: Brief positive review
- bought_past_month: integer between 100 and 10000
- country_of_origin: Country (USA, China, Japan, Germany, India)

Return ONLY a valid JSON array of {count} product objects. No markdown, no explanation.

Example format:
[
  {{
    "title": "Apple MacBook Pro 16",
    "brand": "Apple",
    "description": "The Apple MacBook Pro 16 represents...",
    "initial_price": 2499.99,
    "final_price": 2299.99,
    "rating": 4.8,
    "reviews_count": 1250,
    "item_weight": "4.3 pounds",
    "product_dimensions": "14 x 9.7 x 0.6 inches",
    "model_number": "MBP16-2024",
    "features": ["M3 Pro chip", "16-inch Liquid Retina XDR", "Up to 22 hours battery", "1080p FaceTime HD camera", "Six-speaker sound system"],
    "top_review": "Best laptop I've ever owned. The performance is incredible!",
    "bought_past_month": 3421,
    "country_of_origin": "China"
  }}
]"""

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "You are a product data generator. Return only valid JSON arrays."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.9,
            max_tokens=4000
        )
        
        content = response.choices[0].message.content.strip()
        
        # Remove markdown code blocks if present
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
            content = content.strip()
        
        products = json.loads(content)
        return products
    
    except Exception as e:
        print(f"Error generating batch: {e}")
        return []

def enrich_product_data(product, category, subcategory, index):
    """Enrich generated product with additional required fields"""
    
    # Generate unique ASIN
    asin = f"B{random.randint(10000000, 99999999)}"
    
    # Calculate discount
    discount_percent = 0
    if product['initial_price'] > product['final_price']:
        discount_percent = round((1 - product['final_price'] / product['initial_price']) * 100)
    
    # Random timestamp within last year
    days_ago = random.randint(1, 365)
    timestamp = datetime.now() - timedelta(days=days_ago)
    
    # Sellers
    sellers = ["Amazon.com", "Walmart", "Target", "BestBuy", "FastShip Store", "PremiumRetail", "DirectSeller"]
    seller = random.choice(sellers)
    
    # Availability
    availability = "In Stock" if random.random() > 0.15 else "Out of Stock"
    
    # Image URL (generic placeholder based on category)
    image_url = f"https://source.unsplash.com/600x400/?{category.lower().replace(' ', '%20')},{product['brand'].lower().replace(' ', '%20')}"
    
    # Categories as JSON-like string
    categories_str = json.dumps([category, subcategory, product['brand'], product['title'].split()[0]])
    
    # Delivery options
    delivery_days = random.choice([1, 2, 3, 4, 5])
    delivery = json.dumps([f"FREE delivery in {delivery_days} days", "Fast shipping available"])
    
    # Features as JSON-like string
    features_str = json.dumps(product['features'])
    
    enriched = {
        "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S.000"),
        "title": product['title'],
        "seller_name": seller,
        "brand": product['brand'],
        "description": product['description'],
        "initial_price": product['initial_price'] if random.random() > 0.3 else "",  # 30% have no initial price
        "final_price": product['final_price'],
        "currency": "USD",
        "availability": availability,
        "reviews_count": product['reviews_count'],
        "categories": categories_str,
        "asin": asin,
        "buybox_seller": seller if random.random() > 0.5 else "",
        "number_of_sellers": random.choice([1, 2, 3, 5, 7, 8, 10, 12, 15, 18, 20]) if random.random() > 0.4 else "",
        "root_bs_rank": random.randint(1000, 999999) if random.random() > 0.3 else "",
        "answered_questions": random.randint(10, 500) if random.random() > 0.5 else "",
        "domain": random.randint(1, 10) if random.random() > 0.5 else "",
        "images_count": random.randint(1, 10),
        "url": f"https://example.com/product/{asin}" if random.random() > 0.7 else "",
        "video_count": random.choice([0, 1, 2, 3]),
        "image_url": image_url,
        "item_weight": product['item_weight'],
        "rating": product['rating'],
        "product_dimensions": product['product_dimensions'],
        "seller_id": f"A{random.randint(1000000000000, 9999999999999)}" if random.random() > 0.3 else "",
        "date_first_available": (timestamp + timedelta(days=random.randint(-365, 0))).strftime("%B %d, %Y") if random.random() > 0.4 else "",
        "discount": f"-{discount_percent}%" if discount_percent > 0 else "",
        "model_number": product['model_number'] if random.random() > 0.3 else "",
        "manufacturer": product['brand'],
        "department": category,
        "plus_content": random.choice(["True", "False"]),
        "upc": random.randint(100000000000, 999999999999) if random.random() > 0.5 else "",
        "video": random.choice(["True", "False"]),
        "top_review": product.get('top_review', '') if random.random() > 0.4 else "",
        "variations": "",
        "delivery": delivery,
        "features": features_str,
        "format": "",
        "buybox_prices": "",
        "parent_asin": f"B{random.randint(10000000, 99999999)}" if random.random() > 0.3 else "",
        "input_asin": asin,
        "ingredients": "",
        "origin_url": "",
        "bought_past_month": product['bought_past_month'],
        "is_available": "True" if availability == "In Stock" else "False",
        "root_bs_category": category,
        "bs_category": subcategory,
        "bs_rank": random.randint(100, 9999) if random.random() > 0.3 else "",
        "badge": random.choice(["", "Amazon's Choice", ""]),
        "subcategory_rank": random.randint(100, 9999) if random.random() > 0.5 else "",
        "amazon_choice": random.choice(["True", "False"]),
        "images": "",
        "product_details": "",
        "prices_breakdown": "",
        "country_of_origin": product['country_of_origin']
    }
    
    return enriched

def save_checkpoint(products, filename="checkpoint.json"):
    """Save progress to checkpoint file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(products, f, indent=2)
    print(f"✓ Checkpoint saved: {len(products)} products")

def load_checkpoint(filename="checkpoint.json"):
    """Load products from checkpoint file"""
    if os.path.exists(filename):
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def main():
    print("=" * 80)
    print("AI-Driven Search Engine Dataset Generator")
    print("=" * 80)
    print(f"Target: 2000 products across 14 categories")
    print(f"Model: {OPENAI_MODEL}")
    print("=" * 80)
    
    # Check for existing checkpoint
    all_products = load_checkpoint()
    if all_products:
        print(f"\n✓ Resuming from checkpoint: {len(all_products)} products already generated")
    else:
        print("\n✓ Starting fresh generation...")
    
    total_generated = len(all_products)
    batch_size = 10  # Products per API call
    
    try:
        for category, config in CATEGORY_DISTRIBUTION.items():
            target_count = config['count']
            subcategories = config['subcategories']
            
            # Count existing products for this category
            existing_in_category = sum(1 for p in all_products if p.get('department') == category)
            
            if existing_in_category >= target_count:
                print(f"\n✓ {category}: Already complete ({existing_in_category}/{target_count})")
                continue
            
            remaining = target_count - existing_in_category
            print(f"\n▶ Generating {category}: {remaining} products needed")
            
            category_products = []
            
            while len(category_products) < remaining:
                # Randomly select subcategory
                subcategory = random.choice(subcategories)
                
                # Generate batch
                batch_count = min(batch_size, remaining - len(category_products))
                print(f"  → Generating batch of {batch_count} from {subcategory}...", end=" ")
                
                batch = generate_products_batch(category, subcategory, batch_count)
                
                if batch:
                    # Enrich and add to list
                    for i, product in enumerate(batch):
                        enriched = enrich_product_data(product, category, subcategory, total_generated + i)
                        category_products.append(enriched)
                    
                    print(f"✓ Generated {len(batch)} products")
                    
                    # Add to all products
                    all_products.extend(batch)
                    total_generated = len(all_products)
                    
                    # Save checkpoint every 50 products
                    if total_generated % 50 == 0:
                        save_checkpoint(all_products)
                else:
                    print("✗ Failed, retrying...")
                    time.sleep(2)
                
                # Rate limiting
                time.sleep(1)
            
            print(f"  ✓ Completed {category}: {target_count} products | Total: {total_generated}/2000")
    
    except KeyboardInterrupt:
        print("\n\n⚠ Generation interrupted by user")
        save_checkpoint(all_products)
        print(f"Progress saved: {len(all_products)} products")
        return
    
    except Exception as e:
        print(f"\n\n⚠ Error: {e}")
        save_checkpoint(all_products)
        print(f"Progress saved: {len(all_products)} products")
        return
    
    # Save final dataset as CSV
    print("\n" + "=" * 80)
    print("Saving to datasets.csv...")
    
    with open('datasets.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(all_products)
    
    print(f"✓ Successfully generated {len(all_products)} products")
    print(f"✓ Saved to: datasets.csv")
    print("=" * 80)
    
    # Generate summary statistics
    df = pd.DataFrame(all_products)
    print("\n📊 Dataset Summary:")
    print(f"  Total Products: {len(df)}")
    print(f"  Unique Brands: {df['brand'].nunique()}")
    print(f"  Average Rating: {df['rating'].mean():.2f}")
    print(f"  Price Range: ${df['final_price'].min():.2f} - ${df['final_price'].max():.2f}")
    print(f"  In Stock: {(df['availability'] == 'In Stock').sum()} ({(df['availability'] == 'In Stock').sum() / len(df) * 100:.1f}%)")
    print("\n  Products by Category:")
    for cat, count in df['department'].value_counts().items():
        print(f"    • {cat}: {count}")
    
    # Clean up checkpoint
    if os.path.exists("checkpoint.json"):
        os.remove("checkpoint.json")
        print("\n✓ Checkpoint file cleaned up")

if __name__ == "__main__":
    main()
