#!/usr/bin/env python3
"""
Create a large test database to demonstrate high-performance capabilities
This script can create databases with millions of rows for testing
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import time
import os
import argparse

def create_large_database(db_name: str, num_rows: int = 1000000):
    """Create a large database with specified number of rows"""
    
    print(f"Creating large test database: {db_name}")
    print(f"Target rows: {num_rows:,}")
    
    # Remove existing database
    if os.path.exists(db_name):
        os.remove(db_name)
    
    # Create database with optimizations
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    
    # Apply performance optimizations
    cursor.execute("PRAGMA cache_size = -64000")  # 64MB cache
    cursor.execute("PRAGMA temp_store = MEMORY")
    cursor.execute("PRAGMA mmap_size = 268435456")  # 256MB memory mapping
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.execute("PRAGMA synchronous = NORMAL")
    cursor.execute("PRAGMA page_size = 4096")
    
    # Create large transactions table
    print("Creating transactions table...")
    cursor.execute('''
    CREATE TABLE transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        transaction_date DATE,
        customer_id INTEGER,
        product_id INTEGER,
        amount REAL,
        quantity INTEGER,
        category TEXT,
        region TEXT,
        sales_rep TEXT,
        payment_method TEXT,
        discount_percent REAL,
        tax_amount REAL,
        total_amount REAL,
        status TEXT,
        created_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create customers table
    print("Creating customers table...")
    cursor.execute('''
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT,
        last_name TEXT,
        email TEXT,
        phone TEXT,
        address TEXT,
        city TEXT,
        state TEXT,
        country TEXT,
        postal_code TEXT,
        registration_date DATE,
        customer_type TEXT,
        credit_limit REAL,
        is_active BOOLEAN
    )
    ''')
    
    # Create products table
    cursor.execute('''
    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT,
        category TEXT,
        subcategory TEXT,
        brand TEXT,
        price REAL,
        cost REAL,
        weight REAL,
        dimensions TEXT,
        color TEXT,
        size TEXT,
        stock_quantity INTEGER,
        reorder_level INTEGER,
        supplier_id INTEGER,
        created_date DATE
    )
    ''')
    
    # Generate sample data
    categories = ['Electronics', 'Clothing', 'Books', 'Home', 'Sports', 'Toys', 'Food', 'Beauty', 'Auto', 'Health']
    regions = ['North', 'South', 'East', 'West', 'Central']
    payment_methods = ['Credit Card', 'Debit Card', 'Cash', 'PayPal', 'Bank Transfer']
    statuses = ['Completed', 'Pending', 'Cancelled', 'Refunded']
    
    # Generate customers first (smaller number)
    num_customers = min(100000, num_rows // 10)  # 10% of transactions or max 100k
    print(f"Generating {num_customers:,} customers...")
    
    customer_data = []
    for i in range(num_customers):
        customer_data.append((
            f"Customer_{i}",
            f"LastName_{i}",
            f"customer_{i}@email.com",
            f"+1-555-{random.randint(1000000, 9999999)}",
            f"{random.randint(100, 9999)} Main St",
            f"City_{random.randint(1, 1000)}",
            f"State_{random.randint(1, 50)}",
            "USA",
            f"{random.randint(10000, 99999)}",
            (datetime.now() - timedelta(days=random.randint(1, 1000))).strftime('%Y-%m-%d'),
            random.choice(['Premium', 'Standard', 'Basic']),
            random.uniform(1000, 50000),
            random.choice([True, False])
        ))
        
        if i % 10000 == 0:
            print(f"  Generated {i:,} customers...")
    
    cursor.executemany('''
    INSERT INTO customers (first_name, last_name, email, phone, address, city, state, 
                          country, postal_code, registration_date, customer_type, credit_limit, is_active)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', customer_data)
    
    # Generate products
    num_products = min(50000, num_rows // 20)  # 5% of transactions or max 50k
    print(f"Generating {num_products:,} products...")
    
    product_data = []
    for i in range(num_products):
        category = random.choice(categories)
        product_data.append((
            f"Product_{i}_{category}",
            category,
            f"Sub_{category}_{random.randint(1, 10)}",
            f"Brand_{random.randint(1, 100)}",
            random.uniform(10, 1000),
            random.uniform(5, 500),
            random.uniform(0.1, 50),
            f"{random.randint(10, 100)}x{random.randint(10, 100)}x{random.randint(10, 100)}",
            random.choice(['Red', 'Blue', 'Green', 'Black', 'White']),
            random.choice(['S', 'M', 'L', 'XL', 'XXL']),
            random.randint(0, 1000),
            random.randint(10, 100),
            random.randint(1, 1000),
            (datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d')
        ))
        
        if i % 5000 == 0:
            print(f"  Generated {i:,} products...")
    
    cursor.executemany('''
    INSERT INTO products (product_name, category, subcategory, brand, price, cost, weight,
                         dimensions, color, size, stock_quantity, reorder_level, supplier_id, created_date)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', product_data)
    
    # Generate transactions in batches
    print(f"Generating {num_rows:,} transactions...")
    batch_size = 10000
    batches = (num_rows + batch_size - 1) // batch_size
    
    start_time = time.time()
    
    for batch in range(batches):
        batch_start = batch * batch_size
        batch_end = min((batch + 1) * batch_size, num_rows)
        batch_rows = batch_end - batch_start
        
        transaction_data = []
        for i in range(batch_rows):
            customer_id = random.randint(1, num_customers)
            product_id = random.randint(1, num_products)
            amount = random.uniform(10, 1000)
            quantity = random.randint(1, 10)
            discount = random.uniform(0, 20)
            tax_rate = 0.08
            
            discounted_amount = amount * (1 - discount / 100)
            tax_amount = discounted_amount * tax_rate
            total_amount = discounted_amount + tax_amount
            
            transaction_data.append((
                (datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d'),
                customer_id,
                product_id,
                amount,
                quantity,
                random.choice(categories),
                random.choice(regions),
                f"Rep_{random.randint(1, 100)}",
                random.choice(payment_methods),
                discount,
                tax_amount,
                total_amount,
                random.choice(statuses)
            ))
        
        cursor.executemany('''
        INSERT INTO transactions (transaction_date, customer_id, product_id, amount, quantity,
                                category, region, sales_rep, payment_method, discount_percent,
                                tax_amount, total_amount, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', transaction_data)
        
        # Commit every batch
        conn.commit()
        
        elapsed = time.time() - start_time
        progress = (batch + 1) / batches * 100
        rows_per_sec = (batch_end) / elapsed if elapsed > 0 else 0
        
        print(f"  Batch {batch + 1}/{batches} ({progress:.1f}%) - "
              f"{batch_end:,} rows - {rows_per_sec:.0f} rows/sec")
    
    # Create indexes for performance
    print("Creating indexes...")
    cursor.execute("CREATE INDEX idx_transactions_date ON transactions(transaction_date)")
    cursor.execute("CREATE INDEX idx_transactions_customer ON transactions(customer_id)")
    cursor.execute("CREATE INDEX idx_transactions_product ON transactions(product_id)")
    cursor.execute("CREATE INDEX idx_transactions_category ON transactions(category)")
    cursor.execute("CREATE INDEX idx_transactions_region ON transactions(region)")
    cursor.execute("CREATE INDEX idx_customers_email ON customers(email)")
    cursor.execute("CREATE INDEX idx_products_category ON products(category)")
    
    # Create a view for testing
    cursor.execute('''
    CREATE VIEW transaction_summary AS
    SELECT 
        t.id,
        t.transaction_date,
        c.first_name || ' ' || c.last_name as customer_name,
        p.product_name,
        t.category,
        t.region,
        t.total_amount,
        t.status
    FROM transactions t
    JOIN customers c ON t.customer_id = c.customer_id
    JOIN products p ON t.product_id = p.product_id
    ''')
    
    conn.commit()
    conn.close()
    
    total_time = time.time() - start_time
    file_size = os.path.getsize(db_name) / (1024 * 1024)  # MB
    
    print(f"\nDatabase creation completed!")
    print(f"File: {db_name}")
    print(f"Size: {file_size:.1f} MB")
    print(f"Total time: {total_time:.1f} seconds")
    print(f"Average speed: {num_rows / total_time:.0f} rows/second")
    print(f"\nTables created:")
    print(f"  - transactions: {num_rows:,} rows")
    print(f"  - customers: {num_customers:,} rows")
    print(f"  - products: {num_products:,} rows")
    print(f"  - transaction_summary: view with joins")

def main():
    parser = argparse.ArgumentParser(description='Create large test database')
    parser.add_argument('--rows', type=int, default=1000000,
                       help='Number of transaction rows to create (default: 1,000,000)')
    parser.add_argument('--name', type=str, default='large_test.db',
                       help='Database filename (default: large_test.db)')
    
    args = parser.parse_args()
    
    print("Large Database Generator")
    print("=" * 50)
    print(f"This will create a database with {args.rows:,} transaction rows")
    print("This may take several minutes for large datasets...")
    
    response = input("Continue? (y/N): ")
    if response.lower() != 'y':
        print("Cancelled.")
        return
    
    create_large_database(args.name, args.rows)
    
    print(f"\nYou can now test the high-performance SQLite viewer with:")
    print(f"  python3 sqlite_viewer.py")
    print(f"Then open '{args.name}' to see chunked loading in action!")

if __name__ == "__main__":
    main()