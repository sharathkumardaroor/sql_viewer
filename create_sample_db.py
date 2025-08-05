#!/usr/bin/env python3
"""
Create a sample SQLite database for testing the SQLite Viewer
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

def create_sample_database():
    """Create a sample database with multiple tables and realistic data"""
    
    # Create database
    conn = sqlite3.connect('sample_database.db')
    cursor = conn.cursor()
    
    # Create customers table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS customers (
        customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        email TEXT UNIQUE,
        phone TEXT,
        city TEXT,
        country TEXT,
        registration_date DATE,
        is_active BOOLEAN DEFAULT 1
    )
    ''')
    
    # Create products table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        category TEXT,
        price REAL NOT NULL,
        stock_quantity INTEGER DEFAULT 0,
        description TEXT,
        created_date DATE
    )
    ''')
    
    # Create orders table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        product_id INTEGER,
        quantity INTEGER NOT NULL,
        order_date DATE,
        total_amount REAL,
        status TEXT DEFAULT 'pending',
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
        FOREIGN KEY (product_id) REFERENCES products (product_id)
    )
    ''')
    
    # Generate sample data
    print("Generating sample data...")
    
    # Sample customers data
    first_names = ['John', 'Jane', 'Mike', 'Sarah', 'David', 'Lisa', 'Tom', 'Emma', 'Chris', 'Anna',
                   'Robert', 'Maria', 'James', 'Linda', 'Michael', 'Patricia', 'William', 'Jennifer']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis',
                  'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson']
    cities = ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix', 'Philadelphia', 'San Antonio',
              'San Diego', 'Dallas', 'San Jose', 'Austin', 'Jacksonville', 'Fort Worth', 'Columbus']
    countries = ['USA', 'Canada', 'UK', 'Germany', 'France', 'Australia', 'Japan', 'Brazil']
    
    customers_data = []
    for i in range(100):
        first_name = random.choice(first_names)
        last_name = random.choice(last_names)
        email = f"{first_name.lower()}.{last_name.lower()}{i}@email.com"
        phone = f"+1-{random.randint(100,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}"
        city = random.choice(cities)
        country = random.choice(countries)
        reg_date = datetime.now() - timedelta(days=random.randint(1, 365))
        is_active = random.choice([True, False])
        
        customers_data.append((first_name, last_name, email, phone, city, country, 
                             reg_date.strftime('%Y-%m-%d'), is_active))
    
    cursor.executemany('''
    INSERT INTO customers (first_name, last_name, email, phone, city, country, registration_date, is_active)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', customers_data)
    
    # Sample products data
    categories = ['Electronics', 'Clothing', 'Books', 'Home & Garden', 'Sports', 'Toys', 'Food', 'Beauty']
    product_names = {
        'Electronics': ['Laptop', 'Smartphone', 'Tablet', 'Headphones', 'Camera', 'Smart Watch'],
        'Clothing': ['T-Shirt', 'Jeans', 'Dress', 'Jacket', 'Shoes', 'Hat'],
        'Books': ['Novel', 'Textbook', 'Biography', 'Cookbook', 'Travel Guide', 'Dictionary'],
        'Home & Garden': ['Chair', 'Table', 'Lamp', 'Plant', 'Vase', 'Mirror'],
        'Sports': ['Basketball', 'Tennis Racket', 'Running Shoes', 'Yoga Mat', 'Dumbbells', 'Bicycle'],
        'Toys': ['Action Figure', 'Board Game', 'Puzzle', 'Doll', 'Building Blocks', 'Remote Car'],
        'Food': ['Chocolate', 'Coffee', 'Tea', 'Cookies', 'Pasta', 'Sauce'],
        'Beauty': ['Shampoo', 'Lipstick', 'Perfume', 'Face Cream', 'Nail Polish', 'Mascara']
    }
    
    products_data = []
    for i in range(200):
        category = random.choice(categories)
        product_name = f"{random.choice(product_names[category])} {random.choice(['Pro', 'Deluxe', 'Premium', 'Standard', 'Basic'])}"
        price = round(random.uniform(10, 1000), 2)
        stock = random.randint(0, 100)
        description = f"High quality {product_name.lower()} in {category.lower()} category"
        created_date = datetime.now() - timedelta(days=random.randint(1, 180))
        
        products_data.append((product_name, category, price, stock, description, 
                            created_date.strftime('%Y-%m-%d')))
    
    cursor.executemany('''
    INSERT INTO products (product_name, category, price, stock_quantity, description, created_date)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', products_data)
    
    # Sample orders data
    orders_data = []
    statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
    
    for i in range(500):
        customer_id = random.randint(1, 100)
        product_id = random.randint(1, 200)
        quantity = random.randint(1, 5)
        
        # Get product price
        cursor.execute('SELECT price FROM products WHERE product_id = ?', (product_id,))
        price = cursor.fetchone()[0]
        total_amount = round(price * quantity, 2)
        
        order_date = datetime.now() - timedelta(days=random.randint(1, 90))
        status = random.choice(statuses)
        
        orders_data.append((customer_id, product_id, quantity, order_date.strftime('%Y-%m-%d'), 
                          total_amount, status))
    
    cursor.executemany('''
    INSERT INTO orders (customer_id, product_id, quantity, order_date, total_amount, status)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', orders_data)
    
    # Create some additional tables for testing
    
    # Employee table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS employees (
        emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        department TEXT,
        salary REAL,
        hire_date DATE,
        manager_id INTEGER,
        FOREIGN KEY (manager_id) REFERENCES employees (emp_id)
    )
    ''')
    
    departments = ['Sales', 'Marketing', 'IT', 'HR', 'Finance', 'Operations']
    employees_data = []
    
    for i in range(50):
        name = f"{random.choice(first_names)} {random.choice(last_names)}"
        department = random.choice(departments)
        salary = round(random.uniform(30000, 120000), 2)
        hire_date = datetime.now() - timedelta(days=random.randint(30, 1825))  # 1 month to 5 years
        manager_id = random.randint(1, 10) if i > 10 else None  # First 10 are managers
        
        employees_data.append((name, department, salary, hire_date.strftime('%Y-%m-%d'), manager_id))
    
    cursor.executemany('''
    INSERT INTO employees (name, department, salary, hire_date, manager_id)
    VALUES (?, ?, ?, ?, ?)
    ''', employees_data)
    
    # Commit changes and close
    conn.commit()
    conn.close()
    
    print("Sample database 'sample_database.db' created successfully!")
    print("\nTables created:")
    print("- customers (100 records)")
    print("- products (200 records)")
    print("- orders (500 records)")
    print("- employees (50 records)")
    print("\nYou can now open this database in the SQLite Viewer to explore the data.")

if __name__ == "__main__":
    create_sample_database()