
import utils
import pandas as pd

try:
    df = utils.load_data()
    print(f"Total rows: {len(df)}")
    print(f"Columns: {df.columns.tolist()}")
    
    unique_products = df['product_name'].unique()
    print(f"Unique Products Count: {len(unique_products)}")
    print("Top 10 Unique Products:")
    for p in unique_products[:10]:
        print(f" - {str(p)[:50]}...")
        
    # Check first few rows
    print("\nFirst 3 rows:")
    print(df.head(3).to_string())

except Exception as e:
    print(f"Error: {e}")
