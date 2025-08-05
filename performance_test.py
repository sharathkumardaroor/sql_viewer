#!/usr/bin/env python3
"""
Performance test script for the high-performance SQLite viewer
Tests memory usage, loading speed, and chunked data handling
"""

import sqlite3
import pandas as pd
import time
import psutil
import os
import gc
from typing import Dict, List, Tuple

class PerformanceTest:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self.results = {}
        
    def setup_connection(self):
        """Setup optimized database connection"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        cursor = self.conn.cursor()
        
        # Apply performance optimizations
        cursor.execute("PRAGMA cache_size = -64000")  # 64MB cache
        cursor.execute("PRAGMA temp_store = MEMORY")
        cursor.execute("PRAGMA mmap_size = 268435456")  # 256MB memory mapping
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.execute("PRAGMA synchronous = NORMAL")
        cursor.execute("PRAGMA page_size = 4096")
        
    def get_memory_usage(self) -> float:
        """Get current memory usage in MB"""
        process = psutil.Process()
        return process.memory_info().rss / 1024 / 1024
    
    def test_table_info(self) -> Dict:
        """Test getting table information"""
        print("Testing table information retrieval...")
        
        start_time = time.time()
        start_memory = self.get_memory_usage()
        
        cursor = self.conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        table_info = {}
        for table in tables:
            table_name = table[0]
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
            row_count = cursor.fetchone()[0]
            
            # Get column info
            cursor.execute(f"PRAGMA table_info(`{table_name}`)")
            columns = cursor.fetchall()
            
            table_info[table_name] = {
                'rows': row_count,
                'columns': len(columns)
            }
        
        end_time = time.time()
        end_memory = self.get_memory_usage()
        
        result = {
            'tables_found': len(tables),
            'total_rows': sum(info['rows'] for info in table_info.values()),
            'time_taken': end_time - start_time,
            'memory_used': end_memory - start_memory,
            'table_info': table_info
        }
        
        print(f"  Found {len(tables)} tables with {result['total_rows']:,} total rows")
        print(f"  Time: {result['time_taken']:.2f} seconds")
        print(f"  Memory: {result['memory_used']:.1f} MB")
        
        return result
    
    def test_chunked_loading(self, table_name: str, chunk_sizes: List[int]) -> Dict:
        """Test chunked data loading with different chunk sizes"""
        print(f"\nTesting chunked loading for table: {table_name}")
        
        # Get total rows
        cursor = self.conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
        total_rows = cursor.fetchone()[0]
        
        print(f"  Total rows: {total_rows:,}")
        
        results = {}
        
        for chunk_size in chunk_sizes:
            print(f"  Testing chunk size: {chunk_size:,}")
            
            start_time = time.time()
            start_memory = self.get_memory_usage()
            
            # Load first chunk
            query = f"SELECT * FROM `{table_name}` LIMIT {chunk_size}"
            df = pd.read_sql_query(query, self.conn)
            
            end_time = time.time()
            end_memory = self.get_memory_usage()
            
            # Force garbage collection
            del df
            gc.collect()
            
            results[chunk_size] = {
                'rows_loaded': min(chunk_size, total_rows),
                'time_taken': end_time - start_time,
                'memory_used': end_memory - start_memory,
                'rows_per_second': min(chunk_size, total_rows) / (end_time - start_time)
            }
            
            print(f"    Loaded {results[chunk_size]['rows_loaded']:,} rows in {results[chunk_size]['time_taken']:.2f}s")
            print(f"    Speed: {results[chunk_size]['rows_per_second']:.0f} rows/sec")
            print(f"    Memory: {results[chunk_size]['memory_used']:.1f} MB")
        
        return results
    
    def test_pagination_performance(self, table_name: str, chunk_size: int = 1000) -> Dict:
        """Test pagination performance across multiple chunks"""
        print(f"\nTesting pagination performance...")
        
        cursor = self.conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
        total_rows = cursor.fetchone()[0]
        
        total_chunks = (total_rows + chunk_size - 1) // chunk_size
        test_chunks = min(10, total_chunks)  # Test first 10 chunks
        
        print(f"  Total chunks: {total_chunks:,}")
        print(f"  Testing first {test_chunks} chunks...")
        
        chunk_times = []
        memory_usage = []
        
        for chunk_id in range(test_chunks):
            offset = chunk_id * chunk_size
            
            start_time = time.time()
            start_memory = self.get_memory_usage()
            
            query = f"SELECT * FROM `{table_name}` LIMIT {chunk_size} OFFSET {offset}"
            df = pd.read_sql_query(query, self.conn)
            
            end_time = time.time()
            end_memory = self.get_memory_usage()
            
            chunk_time = end_time - start_time
            chunk_memory = end_memory - start_memory
            
            chunk_times.append(chunk_time)
            memory_usage.append(chunk_memory)
            
            # Clean up
            del df
            gc.collect()
            
            if chunk_id % 2 == 0:
                print(f"    Chunk {chunk_id + 1}: {chunk_time:.2f}s, {chunk_memory:.1f} MB")
        
        result = {
            'chunks_tested': test_chunks,
            'avg_time_per_chunk': sum(chunk_times) / len(chunk_times),
            'min_time': min(chunk_times),
            'max_time': max(chunk_times),
            'avg_memory_per_chunk': sum(memory_usage) / len(memory_usage),
            'total_time': sum(chunk_times)
        }
        
        print(f"  Average time per chunk: {result['avg_time_per_chunk']:.2f}s")
        print(f"  Time range: {result['min_time']:.2f}s - {result['max_time']:.2f}s")
        print(f"  Average memory per chunk: {result['avg_memory_per_chunk']:.1f} MB")
        
        return result
    
    def test_filtering_performance(self, table_name: str) -> Dict:
        """Test filtering performance with different conditions"""
        print(f"\nTesting filtering performance...")
        
        # Get column information to create appropriate filters
        cursor = self.conn.cursor()
        cursor.execute(f"PRAGMA table_info(`{table_name}`)")
        columns_info = cursor.fetchall()
        columns = {col[1]: col[2] for col in columns_info}  # name: type
        
        # Create filters based on available columns
        filters = []
        
        # Find text columns for text search
        text_columns = [name for name, type_ in columns.items() if 'TEXT' in type_.upper() or 'VARCHAR' in type_.upper()]
        if text_columns:
            col = text_columns[0]
            filters.append(("Text search", f"`{col}` LIKE '%a%'"))
        
        # Find numeric columns for range filter
        numeric_columns = [name for name, type_ in columns.items() if any(t in type_.upper() for t in ['INT', 'REAL', 'NUMERIC', 'DECIMAL'])]
        if numeric_columns:
            col = numeric_columns[0]
            filters.append(("Range filter", f"`{col}` > 0"))
        
        # Find date columns
        date_columns = [name for name, type_ in columns.items() if 'DATE' in type_.upper() or 'TIME' in type_.upper()]
        if date_columns:
            col = date_columns[0]
            filters.append(("Date filter", f"`{col}` IS NOT NULL"))
        
        # Add a simple row limit test
        filters.append(("Row limit", "1=1"))
        
        if not filters:
            filters = [("Basic filter", "1=1")]
        
        results = {}
        
        for filter_name, condition in filters:
            print(f"  Testing: {filter_name}")
            
            start_time = time.time()
            start_memory = self.get_memory_usage()
            
            query = f"SELECT COUNT(*) FROM `{table_name}` WHERE {condition}"
            cursor = self.conn.cursor()
            cursor.execute(query)
            count = cursor.fetchone()[0]
            
            # Also test loading filtered data
            query = f"SELECT * FROM `{table_name}` WHERE {condition} LIMIT 1000"
            df = pd.read_sql_query(query, self.conn)
            
            end_time = time.time()
            end_memory = self.get_memory_usage()
            
            results[filter_name] = {
                'matching_rows': count,
                'loaded_rows': len(df),
                'time_taken': end_time - start_time,
                'memory_used': end_memory - start_memory
            }
            
            print(f"    Found {count:,} matching rows in {results[filter_name]['time_taken']:.2f}s")
            
            # Clean up
            del df
            gc.collect()
        
        return results
    
    def test_memory_stress(self, table_name: str) -> Dict:
        """Test memory usage under stress conditions"""
        print(f"\nTesting memory stress conditions...")
        
        initial_memory = self.get_memory_usage()
        print(f"  Initial memory: {initial_memory:.1f} MB")
        
        # Test loading multiple chunks without cleanup
        chunk_size = 5000
        chunks_to_load = 10
        
        chunks = []
        memory_progression = [initial_memory]
        
        for i in range(chunks_to_load):
            offset = i * chunk_size
            query = f"SELECT * FROM `{table_name}` LIMIT {chunk_size} OFFSET {offset}"
            df = pd.read_sql_query(query, self.conn)
            chunks.append(df)
            
            current_memory = self.get_memory_usage()
            memory_progression.append(current_memory)
            
            print(f"    Loaded chunk {i + 1}: {current_memory:.1f} MB (+{current_memory - memory_progression[-2]:.1f} MB)")
        
        peak_memory = max(memory_progression)
        
        # Clean up and measure memory recovery
        del chunks
        gc.collect()
        
        final_memory = self.get_memory_usage()
        
        result = {
            'initial_memory': initial_memory,
            'peak_memory': peak_memory,
            'final_memory': final_memory,
            'memory_increase': peak_memory - initial_memory,
            'memory_recovered': peak_memory - final_memory,
            'chunks_loaded': chunks_to_load,
            'rows_per_chunk': chunk_size
        }
        
        print(f"  Peak memory: {peak_memory:.1f} MB")
        print(f"  Memory increase: {result['memory_increase']:.1f} MB")
        print(f"  Memory recovered: {result['memory_recovered']:.1f} MB")
        print(f"  Final memory: {final_memory:.1f} MB")
        
        return result
    
    def run_all_tests(self) -> Dict:
        """Run all performance tests"""
        print("SQLite Viewer Performance Test")
        print("=" * 50)
        print(f"Database: {self.db_path}")
        print(f"File size: {os.path.getsize(self.db_path) / (1024*1024):.1f} MB")
        
        self.setup_connection()
        
        # Test 1: Table information
        self.results['table_info'] = self.test_table_info()
        
        # Find the largest table for testing
        largest_table = max(self.results['table_info']['table_info'].items(), 
                          key=lambda x: x[1]['rows'])
        table_name = largest_table[0]
        
        print(f"\nUsing largest table '{table_name}' for performance tests...")
        
        # Test 2: Chunked loading
        chunk_sizes = [100, 500, 1000, 2000, 5000]
        self.results['chunked_loading'] = self.test_chunked_loading(table_name, chunk_sizes)
        
        # Test 3: Pagination
        self.results['pagination'] = self.test_pagination_performance(table_name)
        
        # Test 4: Filtering
        self.results['filtering'] = self.test_filtering_performance(table_name)
        
        # Test 5: Memory stress
        self.results['memory_stress'] = self.test_memory_stress(table_name)
        
        self.conn.close()
        
        return self.results
    
    def print_summary(self):
        """Print performance test summary"""
        print("\n" + "=" * 50)
        print("PERFORMANCE TEST SUMMARY")
        print("=" * 50)
        
        # Table info summary
        table_info = self.results['table_info']
        print(f"Database Analysis:")
        print(f"  Tables: {table_info['tables_found']}")
        print(f"  Total rows: {table_info['total_rows']:,}")
        print(f"  Analysis time: {table_info['time_taken']:.2f}s")
        
        # Best chunk size
        chunked = self.results['chunked_loading']
        best_chunk = max(chunked.items(), key=lambda x: x[1]['rows_per_second'])
        print(f"\nOptimal chunk size: {best_chunk[0]:,} rows")
        print(f"  Speed: {best_chunk[1]['rows_per_second']:.0f} rows/second")
        print(f"  Memory: {best_chunk[1]['memory_used']:.1f} MB")
        
        # Pagination performance
        pagination = self.results['pagination']
        print(f"\nPagination Performance:")
        print(f"  Average time per page: {pagination['avg_time_per_chunk']:.2f}s")
        print(f"  Memory per page: {pagination['avg_memory_per_chunk']:.1f} MB")
        
        # Memory efficiency
        memory = self.results['memory_stress']
        if memory['memory_increase'] > 0:
            efficiency = (memory['memory_recovered'] / memory['memory_increase']) * 100
        else:
            efficiency = 100.0  # No memory increase means perfect efficiency
        print(f"\nMemory Management:")
        print(f"  Peak usage: {memory['peak_memory']:.1f} MB")
        print(f"  Recovery rate: {efficiency:.1f}%")
        
        print(f"\nRecommendations:")
        print(f"  - Use chunk size: {best_chunk[0]:,} rows")
        print(f"  - Expected memory usage: ~{best_chunk[1]['memory_used'] * 2:.0f} MB")
        print(f"  - Suitable for tables up to: {best_chunk[1]['rows_per_second'] * 60:,.0f} rows/minute loading")

def main():
    import sys
    
    if len(sys.argv) != 2:
        print("Usage: python3 performance_test.py <database_file>")
        print("\nExample:")
        print("  python3 performance_test.py sample_database.db")
        print("  python3 performance_test.py large_test.db")
        return
    
    db_path = sys.argv[1]
    
    if not os.path.exists(db_path):
        print(f"Error: Database file '{db_path}' not found")
        return
    
    test = PerformanceTest(db_path)
    test.run_all_tests()
    test.print_summary()

if __name__ == "__main__":
    main()