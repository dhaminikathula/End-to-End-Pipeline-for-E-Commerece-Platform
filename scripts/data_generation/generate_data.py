import pandas as pd
import numpy as np
from faker import Faker
import yaml
import json
import os
import random
from datetime import datetime, timedelta

# Initialize Faker
fake = Faker()

def load_config():
    with open('config/config.yaml', 'r') as file:
        return yaml.safe_load(file)

def generate_customers(num_customers: int) -> pd.DataFrame:
    customers = []
    for i in range(1, num_customers + 1):
        customers.append({
            'customer_id': f'CUST{i:04d}',
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'email': fake.unique.email(),
            'phone': fake.phone_number(),
            'registration_date': fake.date_between(start_date='-2y', end_date='today'),
            'city': fake.city(),
            'state': fake.state(),
            'country': fake.country(),
            'age_group': random.choice(['18-25', '26-35', '36-45', '46-60', '60+'])
        })
    return pd.DataFrame(customers)

def generate_products(num_products: int) -> pd.DataFrame:
    products = []
    categories = {
        'Electronics': ['Smartphone', 'Laptop', 'Headphones', 'Camera', 'Smartwatch'],
        'Clothing': ['T-Shirt', 'Jeans', 'Jacket', 'Dress', 'Shoes'],
        'Home & Kitchen': ['Blender', 'Coffee Maker', 'Toaster', 'Cookware', 'Bedding'],
        'Books': ['Fiction', 'Non-Fiction', 'Mystery', 'Sci-Fi', 'Biography'],
        'Sports': ['Football', 'Basketball', 'Tennis Racket', 'Yoga Mat', 'Dumbbells'],
        'Beauty': ['Lipstick', 'Foundation', 'Perfume', 'Skincare', 'Shampoo']
    }
    
    for i in range(1, num_products + 1):
        category = random.choice(list(categories.keys()))
        sub_category = random.choice(categories[category])
        price = round(random.uniform(10, 1000), 2)
        cost = round(price * random.uniform(0.5, 0.9), 2)  # Ensure positive margin
        
        products.append({
            'product_id': f'PROD{i:04d}',
            'product_name': f'{fake.word().capitalize()} {sub_category}',
            'category': category,
            'sub_category': sub_category,
            'price': price,
            'cost': cost,
            'brand': fake.company(),
            'stock_quantity': random.randint(0, 1000),
            'supplier_id': f'SUP{random.randint(1, 50):03d}'
        })
    return pd.DataFrame(products)

def generate_transactions(num_transactions: int, customers_df: pd.DataFrame) -> pd.DataFrame:
    transactions = []
    customer_ids = customers_df['customer_id'].tolist()
    
    for i in range(1, num_transactions + 1):
        transactions.append({
            'transaction_id': f'TXN{i:05d}',
            'customer_id': random.choice(customer_ids),
            'transaction_date': fake.date_between(start_date='-1y', end_date='today'),
            'transaction_time': fake.time(),
            'payment_method': random.choice(['Credit Card', 'Debit Card', 'UPI', 'Cash on Delivery', 'Net Banking']),
            'shipping_address': fake.address().replace('\n', ', '),
            'total_amount': 0.0  # Will be calculated later
        })
    return pd.DataFrame(transactions)

def generate_transaction_items(transactions_df: pd.DataFrame, products_df: pd.DataFrame) -> pd.DataFrame:
    items = []
    transaction_ids = transactions_df['transaction_id'].tolist()
    product_ids = products_df['product_id'].tolist()
    product_prices = dict(zip(products_df['product_id'], products_df['price']))
    
    item_count = 1
    txn_totals = {txn_id: 0.0 for txn_id in transaction_ids}
    
    for txn_id in transaction_ids:
        num_items = random.randint(1, 5)
        selected_products = random.sample(product_ids, num_items)
        
        for prod_id in selected_products:
            quantity = random.randint(1, 3)
            unit_price = product_prices[prod_id]
            discount = random.choice([0, 5, 10, 15, 20])
            line_total = round(quantity * unit_price * (1 - discount/100), 2)
            
            items.append({
                'item_id': f'ITEM{item_count:05d}',
                'transaction_id': txn_id,
                'product_id': prod_id,
                'quantity': quantity,
                'unit_price': unit_price,
                'discount_percentage': discount,
                'line_total': line_total
            })
            txn_totals[txn_id] += line_total
            item_count += 1
            
    # Update transaction totals in transactions_df
    transactions_df['total_amount'] = transactions_df['transaction_id'].map(txn_totals).round(2)
    
    return pd.DataFrame(items)

def validate_referential_integrity(customers, products, transactions, items) -> dict:
    orphans_txn_cust = transactions[~transactions['customer_id'].isin(customers['customer_id'])].shape[0]
    orphans_item_txn = items[~items['transaction_id'].isin(transactions['transaction_id'])].shape[0]
    orphans_item_prod = items[~items['product_id'].isin(products['product_id'])].shape[0]
    
    return {
        'orphans_txn_cust': orphans_txn_cust,
        'orphans_item_txn': orphans_item_txn,
        'orphans_item_prod': orphans_item_prod,
        'quality_score': 100 if (orphans_txn_cust + orphans_item_txn + orphans_item_prod) == 0 else 0
    }

if __name__ == "__main__":
    config = load_config()
    
    print("Generating Customers...")
    customers_df = generate_customers(config['data_generation']['customers_count'])
    customers_df.to_csv('data/raw/customers.csv', index=False)
    
    print("Generating Products...")
    products_df = generate_products(config['data_generation']['products_count'])
    products_df.to_csv('data/raw/products.csv', index=False)
    
    print("Generating Transactions...")
    transactions_df = generate_transactions(config['data_generation']['transactions_count'], customers_df)
    
    print("Generating Transaction Items...")
    items_df = generate_transaction_items(transactions_df, products_df)
    
    # Save Transactions after updating totals
    transactions_df.to_csv('data/raw/transactions.csv', index=False)
    items_df.to_csv('data/raw/transaction_items.csv', index=False)
    
    print("Validating Data...")
    validation = validate_referential_integrity(customers_df, products_df, transactions_df, items_df)
    
    metadata = {
        'timestamp': datetime.now().isoformat(),
        'counts': {
            'customers': len(customers_df),
            'products': len(products_df),
            'transactions': len(transactions_df),
            'items': len(items_df)
        },
        'validation': validation
    }
    
    with open('data/raw/generation_metadata.json', 'w') as f:
        json.dump(metadata, f, indent=4)
        
    print("Data Generation Complete. Metadata saved.")
