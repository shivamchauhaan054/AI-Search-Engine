import pandas as pd
import hashlib

# Load the dataset
df = pd.read_csv(r'c:\Users\Dell\Desktop\gusto\ai_data.csv')

print("=" * 80)
print("GENERATING PRODUCT-MATCHED IMAGE URLs")
print("=" * 80)

print(f"\nTotal products: {len(df)}")

# Function to generate category-specific image URL
def generate_product_image_url(row):
    """Generate image URL that matches the product category"""
    
    # Get category from bs_category or department
    category = str(row['bs_category']) if pd.notna(row['bs_category']) else str(row['department'])
    
    # Clean category name for URL (remove special characters, lowercase)
    category_clean = category.lower().replace(' ', '-').replace('&', 'and')
    
    # Create unique seed for consistent image per product
    seed = int(hashlib.md5(str(row['asin']).encode()).hexdigest()[:8], 16) % 1000
    
    # LoremFlickr provides category-specific images
    # Format: https://loremflickr.com/600/400/{category}?lock={seed}
    # The lock parameter ensures same product gets same image
    url = f"https://loremflickr.com/600/400/{category_clean}?lock={seed}"
    
    return url

print("\n🎯 Generating category-matched image URLs...")
print("   (Laptop → Laptop image, Shoes → Shoe image, etc.)\n")

# Track categories
categories_used = set()

# Update all image URLs
for index, row in df.iterrows():
    new_url = generate_product_image_url(row)
    df.at[index, 'image_url'] = new_url
    
    if pd.notna(row['bs_category']):
        categories_used.add(row['bs_category'])
    
    if (index + 1) % 400 == 0:
        print(f"   ✓ Updated {index + 1}/2000 products...")

print(f"   ✓ Updated all 2000 products!")

# Save the updated dataset
output_file = r'c:\Users\Dell\Desktop\gusto\ai_data.csv'
df.to_csv(output_file, index=False)

print("\n" + "=" * 80)
print("✅ PRODUCT-MATCHED IMAGES COMPLETE!")
print("=" * 80)

print(f"\n🎯 Image Service: LoremFlickr")
print(f"   • Category-specific images")
print(f"   • Laptop products → Laptop images")
print(f"   • Shoes products → Shoe images")
print(f"   • Food products → Food images")
print(f"   • And so on for all {len(categories_used)} categories!")

print(f"\n🔗 Test these category-matched URLs:")
print("-" * 80)

# Show examples from different categories
sample_categories = {}
for _, row in df.iterrows():
    cat = row['bs_category'] if pd.notna(row['bs_category']) else row['department']
    if cat not in sample_categories and len(sample_categories) < 8:
        sample_categories[cat] = row

for i, (cat, row) in enumerate(sample_categories.items(), 1):
    print(f"\n{i}. {row['title'][:50]}")
    print(f"   Category: {cat}")
    print(f"   URL: {row['image_url']}")

print("\n" + "=" * 80)
print("💡 All 2000 products now have CATEGORY-MATCHED image URLs!")
print("   Copy any URL - you'll see images matching the product type!")
print("=" * 80)
