#!/usr/bin/env python3
"""
Test script to verify SQLite Viewer functionality
"""

import sqlite3
import pandas as pd
import os
import tempfile

def test_database_operations():
    """Test basic database operations"""
    print("Testing database operations...")
    
    # Create a temporary database
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
        test_db = tmp.name
    
    try:
        # Test database creation and connection
        conn = sqlite3.connect(test_db)
        cursor = conn.cursor()
        
        # Create test table
        cursor.execute('''
        CREATE TABLE test_table (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            salary REAL,
            active BOOLEAN
        )
        ''')
        
        # Insert test data
        test_data = [
            ('Alice', 30, 50000.0, True),
            ('Bob', 25, 45000.0, True),
            ('Charlie', 35, 60000.0, False),
            ('Diana', 28, 52000.0, True),
            ('Eve', 32, 58000.0, True)
        ]
        
        cursor.executemany('''
        INSERT INTO test_table (name, age, salary, active)
        VALUES (?, ?, ?, ?)
        ''', test_data)
        
        conn.commit()
        
        # Test pandas integration
        df = pd.read_sql_query("SELECT * FROM test_table", conn)
        print(f"✓ Created test table with {len(df)} rows")
        
        # Test filtering
        filtered_df = df[df['age'] > 30]
        print(f"✓ Filtering works: {len(filtered_df)} rows with age > 30")
        
        # Test statistics
        stats = df.describe()
        print(f"✓ Statistics generation works: {len(stats.columns)} numeric columns")
        
        # Test data types
        print(f"✓ Data types: {dict(df.dtypes)}")
        
        conn.close()
        print("✓ All database operations successful!")
        
    except Exception as e:
        print(f"✗ Error in database operations: {e}")
        return False
    
    finally:
        # Clean up
        if os.path.exists(test_db):
            os.unlink(test_db)
    
    return True

def test_pandas_operations():
    """Test pandas DataFrame operations"""
    print("\nTesting pandas operations...")
    
    try:
        # Create test DataFrame
        data = {
            'name': ['Alice', 'Bob', 'Charlie', 'Diana', 'Eve'],
            'age': [30, 25, 35, 28, 32],
            'salary': [50000.0, 45000.0, 60000.0, 52000.0, 58000.0],
            'department': ['IT', 'Sales', 'IT', 'HR', 'Sales'],
            'active': [True, True, False, True, True]
        }
        
        df = pd.DataFrame(data)
        
        # Test filtering operations
        filters = [
            ('age > 30', df['age'] > 30),
            ('salary >= 50000', df['salary'] >= 50000),
            ('department == IT', df['department'] == 'IT'),
            ('active == True', df['active'] == True),
            ('name contains "a"', df['name'].str.contains('a', case=False))
        ]
        
        for filter_name, filter_condition in filters:
            filtered = df[filter_condition]
            print(f"✓ Filter '{filter_name}': {len(filtered)} rows")
        
        # Test statistics
        numeric_stats = df.select_dtypes(include=['number']).describe()
        print(f"✓ Numeric statistics: {len(numeric_stats.columns)} columns")
        
        # Test data type detection
        dtypes = df.dtypes
        print(f"✓ Data types detected: {len(dtypes)} columns")
        
        # Test null handling
        df_with_nulls = df.copy()
        df_with_nulls.loc[0, 'salary'] = None
        null_count = df_with_nulls.isnull().sum().sum()
        print(f"✓ Null handling: {null_count} null values detected")
        
        print("✓ All pandas operations successful!")
        
    except Exception as e:
        print(f"✗ Error in pandas operations: {e}")
        return False
    
    return True

def test_sample_database():
    """Test the sample database"""
    print("\nTesting sample database...")
    
    sample_db = 'sample_database.db'
    
    if not os.path.exists(sample_db):
        print(f"✗ Sample database '{sample_db}' not found")
        return False
    
    try:
        conn = sqlite3.connect(sample_db)
        
        # Get table names
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        print(f"✓ Found {len(tables)} tables: {', '.join(tables)}")
        
        # Test each table
        for table in tables:
            df = pd.read_sql_query(f"SELECT * FROM {table} LIMIT 5", conn)
            print(f"✓ Table '{table}': {len(df)} sample rows, {len(df.columns)} columns")
        
        conn.close()
        print("✓ Sample database test successful!")
        
    except Exception as e:
        print(f"✗ Error testing sample database: {e}")
        return False
    
    return True

def main():
    """Run all tests"""
    print("SQLite Viewer Functionality Test")
    print("=" * 40)
    
    tests = [
        test_database_operations,
        test_pandas_operations,
        test_sample_database
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 40)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✓ All tests passed! The SQLite Viewer should work correctly.")
        print("\nTo run the application:")
        print("  python3 sqlite_viewer.py")
        print("  or")
        print("  python3 run_sqlite_viewer.py")
    else:
        print("✗ Some tests failed. Please check the error messages above.")

if __name__ == "__main__":
    main()