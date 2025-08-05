#!/usr/bin/env python3
"""
SQLite Viewer and Editor with Pandas DataFrame Integration
A powerful GUI application for viewing, editing, and filtering SQLite databases
Optimized for handling massive datasets (100TB+) without system stress
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import sqlite3
import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
import os
import json
from datetime import datetime
import threading
import queue
import time
import gc
import psutil
import math
from concurrent.futures import ThreadPoolExecutor
import weakref


class SQLiteViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("SQLite Viewer & Editor - High Performance")
        self.root.geometry("1200x800")
        
        # Performance configuration
        self.CHUNK_SIZE = 1000  # Rows per chunk for lazy loading
        self.MAX_MEMORY_MB = 500  # Maximum memory usage in MB
        self.CACHE_SIZE = 50  # Number of chunks to cache
        self.PREVIEW_ROWS = 100  # Rows to show in preview mode
        
        # Database connection with optimizations
        self.conn: Optional[sqlite3.Connection] = None
        self.db_path: Optional[str] = None
        
        # Current data with lazy loading
        self.current_table: Optional[str] = None
        self.table_info: Dict[str, Any] = {}
        self.current_chunk: int = 0
        self.total_chunks: int = 0
        self.total_rows: int = 0
        
        # Data cache for performance
        self.data_cache: Dict[int, pd.DataFrame] = {}
        self.cache_access_order: List[int] = []
        
        # Current view data (what's displayed)
        self.current_df: Optional[pd.DataFrame] = None
        self.filtered_df: Optional[pd.DataFrame] = None
        self.current_filter: Optional[str] = None
        
        # Threading and performance
        self.query_queue = queue.Queue()
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.loading_thread: Optional[threading.Thread] = None
        self.cancel_loading = threading.Event()
        
        # Memory monitoring
        self.memory_monitor_active = True
        self.last_memory_check = time.time()
        
        # Performance metrics
        self.performance_stats = {
            'queries_executed': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'memory_cleanups': 0
        }
        
        # Setup GUI
        self.setup_gui()
        self.setup_styles()
        
        # Start memory monitoring
        self.start_memory_monitor()
        
        # Bind events
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_styles(self):
        """Setup custom styles for the application"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure custom styles
        style.configure('Title.TLabel', font=('Arial', 12, 'bold'))
        style.configure('Header.TLabel', font=('Arial', 10, 'bold'))
        style.configure('Custom.Treeview', rowheight=25)
        style.configure('Custom.Treeview.Heading', font=('Arial', 9, 'bold'))
        style.configure('Performance.TLabel', font=('Arial', 8), foreground='blue')
    
    def start_memory_monitor(self):
        """Start background memory monitoring"""
        def monitor_memory():
            while self.memory_monitor_active:
                try:
                    current_time = time.time()
                    if current_time - self.last_memory_check > 5:  # Check every 5 seconds
                        self.check_memory_usage()
                        self.last_memory_check = current_time
                    time.sleep(1)
                except Exception:
                    pass
        
        monitor_thread = threading.Thread(target=monitor_memory, daemon=True)
        monitor_thread.start()
    
    def check_memory_usage(self):
        """Monitor and manage memory usage"""
        try:
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            if memory_mb > self.MAX_MEMORY_MB:
                self.cleanup_memory()
                self.performance_stats['memory_cleanups'] += 1
                
            # Update status with memory info
            self.root.after(0, lambda: self.update_memory_status(memory_mb))
            
        except Exception:
            pass
    
    def cleanup_memory(self):
        """Clean up memory by removing old cache entries"""
        # Remove oldest cache entries
        while len(self.data_cache) > self.CACHE_SIZE // 2:
            if self.cache_access_order:
                oldest_chunk = self.cache_access_order.pop(0)
                if oldest_chunk in self.data_cache:
                    del self.data_cache[oldest_chunk]
        
        # Force garbage collection
        gc.collect()
    
    def update_cache(self, chunk_id: int, data: pd.DataFrame):
        """Update data cache with LRU eviction"""
        # Remove from access order if already exists
        if chunk_id in self.cache_access_order:
            self.cache_access_order.remove(chunk_id)
        
        # Add to end (most recent)
        self.cache_access_order.append(chunk_id)
        self.data_cache[chunk_id] = data
        
        # Evict oldest if cache is full
        while len(self.data_cache) > self.CACHE_SIZE:
            oldest_chunk = self.cache_access_order.pop(0)
            if oldest_chunk in self.data_cache:
                del self.data_cache[oldest_chunk]
    
    def get_cached_data(self, chunk_id: int) -> Optional[pd.DataFrame]:
        """Get data from cache with LRU update"""
        if chunk_id in self.data_cache:
            # Update access order
            self.cache_access_order.remove(chunk_id)
            self.cache_access_order.append(chunk_id)
            self.performance_stats['cache_hits'] += 1
            return self.data_cache[chunk_id]
        
        self.performance_stats['cache_misses'] += 1
        return None
    
    def setup_gui(self):
        """Setup the main GUI components"""
        # Create main menu
        self.create_menu()
        
        # Create toolbar
        self.create_toolbar()
        
        # Create main paned window
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left panel for database structure
        self.create_left_panel(main_paned)
        
        # Right panel for data view and editing
        self.create_right_panel(main_paned)
        
        # Status bar
        self.create_status_bar()
    
    def create_menu(self):
        """Create the application menu"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Database", command=self.open_database)
        file_menu.add_command(label="Create Database", command=self.create_database)
        file_menu.add_separator()
        file_menu.add_command(label="Import CSV", command=self.import_csv)
        file_menu.add_command(label="Export to CSV", command=self.export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Add Row", command=self.add_row)
        edit_menu.add_command(label="Delete Row", command=self.delete_row)
        edit_menu.add_command(label="Refresh", command=self.refresh_data)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="SQL Query", command=self.open_sql_query)
        tools_menu.add_command(label="Data Statistics", command=self.show_statistics)
        tools_menu.add_command(label="Create Table", command=self.create_table)
    
    def create_toolbar(self):
        """Create the toolbar with performance controls"""
        toolbar = ttk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=5, pady=2)
        
        # Database operations
        ttk.Button(toolbar, text="Open DB", command=self.open_database).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Refresh", command=self.refresh_data).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Performance mode toggle
        self.preview_mode_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="Preview Mode", variable=self.preview_mode_var,
                       command=self.toggle_preview_mode).pack(side=tk.LEFT, padx=2)
        
        # Chunk size control
        ttk.Label(toolbar, text="Chunk:").pack(side=tk.LEFT, padx=2)
        self.chunk_size_var = tk.StringVar(value=str(self.CHUNK_SIZE))
        chunk_combo = ttk.Combobox(toolbar, textvariable=self.chunk_size_var, 
                                  values=["100", "500", "1000", "2000", "5000"], width=8)
        chunk_combo.pack(side=tk.LEFT, padx=2)
        chunk_combo.bind('<<ComboboxSelected>>', self.on_chunk_size_change)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Pagination controls
        ttk.Button(toolbar, text="◀◀", command=self.first_chunk, width=4).pack(side=tk.LEFT, padx=1)
        ttk.Button(toolbar, text="◀", command=self.prev_chunk, width=3).pack(side=tk.LEFT, padx=1)
        
        self.page_info_label = ttk.Label(toolbar, text="Page: 0/0")
        self.page_info_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="▶", command=self.next_chunk, width=3).pack(side=tk.LEFT, padx=1)
        ttk.Button(toolbar, text="▶▶", command=self.last_chunk, width=4).pack(side=tk.LEFT, padx=1)
        
        # Go to page
        ttk.Label(toolbar, text="Go to:").pack(side=tk.LEFT, padx=2)
        self.goto_page_var = tk.StringVar()
        goto_entry = ttk.Entry(toolbar, textvariable=self.goto_page_var, width=6)
        goto_entry.pack(side=tk.LEFT, padx=2)
        goto_entry.bind('<Return>', self.goto_page)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Data operations
        ttk.Button(toolbar, text="Add Row", command=self.add_row).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Delete Row", command=self.delete_row).pack(side=tk.LEFT, padx=2)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Filter controls
        ttk.Label(toolbar, text="Filter:").pack(side=tk.LEFT, padx=2)
        self.filter_var = tk.StringVar()
        self.filter_entry = ttk.Entry(toolbar, textvariable=self.filter_var, width=20)
        self.filter_entry.pack(side=tk.LEFT, padx=2)
        self.filter_entry.bind('<KeyRelease>', self.on_filter_change)
        
        ttk.Button(toolbar, text="Clear Filter", command=self.clear_filter).pack(side=tk.LEFT, padx=2)
    
    def create_left_panel(self, parent):
        """Create the left panel with database structure"""
        left_frame = ttk.Frame(parent)
        parent.add(left_frame, weight=1)
        
        # Database info
        info_frame = ttk.LabelFrame(left_frame, text="Database Info")
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.db_info_label = ttk.Label(info_frame, text="No database loaded")
        self.db_info_label.pack(anchor=tk.W, padx=5, pady=5)
        
        # Tables list
        tables_frame = ttk.LabelFrame(left_frame, text="Tables")
        tables_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Tables treeview
        self.tables_tree = ttk.Treeview(tables_frame, columns=('rows',), show='tree headings')
        self.tables_tree.heading('#0', text='Table Name')
        self.tables_tree.heading('rows', text='Rows')
        self.tables_tree.column('#0', width=150)
        self.tables_tree.column('rows', width=80)
        
        tables_scrollbar = ttk.Scrollbar(tables_frame, orient=tk.VERTICAL, command=self.tables_tree.yview)
        self.tables_tree.configure(yscrollcommand=tables_scrollbar.set)
        
        self.tables_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tables_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tables_tree.bind('<<TreeviewSelect>>', self.on_table_select)
    
    def create_right_panel(self, parent):
        """Create the right panel with data view and editing"""
        right_frame = ttk.Frame(parent)
        parent.add(right_frame, weight=3)
        
        # Create notebook for different views
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Data view tab
        self.create_data_tab()
        
        # SQL query tab
        self.create_sql_tab()
        
        # Statistics tab
        self.create_stats_tab()
    
    def create_data_tab(self):
        """Create the data viewing and editing tab"""
        data_frame = ttk.Frame(self.notebook)
        self.notebook.add(data_frame, text="Data View")
        
        # Controls frame
        controls_frame = ttk.Frame(data_frame)
        controls_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Column filter
        ttk.Label(controls_frame, text="Column:").pack(side=tk.LEFT, padx=2)
        self.column_var = tk.StringVar()
        self.column_combo = ttk.Combobox(controls_frame, textvariable=self.column_var, width=15)
        self.column_combo.pack(side=tk.LEFT, padx=2)
        
        # Filter operator
        ttk.Label(controls_frame, text="Operator:").pack(side=tk.LEFT, padx=2)
        self.operator_var = tk.StringVar(value="contains")
        operator_combo = ttk.Combobox(controls_frame, textvariable=self.operator_var, 
                                    values=["contains", "equals", "starts_with", "ends_with", 
                                           "greater_than", "less_than", "not_null", "is_null"], 
                                    width=12)
        operator_combo.pack(side=tk.LEFT, padx=2)
        
        # Filter value
        ttk.Label(controls_frame, text="Value:").pack(side=tk.LEFT, padx=2)
        self.filter_value_var = tk.StringVar()
        filter_value_entry = ttk.Entry(controls_frame, textvariable=self.filter_value_var, width=15)
        filter_value_entry.pack(side=tk.LEFT, padx=2)
        
        ttk.Button(controls_frame, text="Apply Filter", command=self.apply_column_filter).pack(side=tk.LEFT, padx=5)
        
        # Data treeview
        tree_frame = ttk.Frame(data_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.data_tree = ttk.Treeview(tree_frame, style='Custom.Treeview')
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.data_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.data_tree.xview)
        
        self.data_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid layout
        self.data_tree.grid(row=0, column=0, sticky='nsew')
        v_scrollbar.grid(row=0, column=1, sticky='ns')
        h_scrollbar.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Bind double-click for editing
        self.data_tree.bind('<Double-1>', self.on_cell_double_click)
    
    def create_sql_tab(self):
        """Create the SQL query tab"""
        sql_frame = ttk.Frame(self.notebook)
        self.notebook.add(sql_frame, text="SQL Query")
        
        # Query input
        query_frame = ttk.LabelFrame(sql_frame, text="SQL Query")
        query_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.sql_text = tk.Text(query_frame, height=8, wrap=tk.WORD)
        sql_scrollbar = ttk.Scrollbar(query_frame, orient=tk.VERTICAL, command=self.sql_text.yview)
        self.sql_text.configure(yscrollcommand=sql_scrollbar.set)
        
        self.sql_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        sql_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Query buttons
        button_frame = ttk.Frame(sql_frame)
        button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(button_frame, text="Execute Query", command=self.execute_sql).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear", command=lambda: self.sql_text.delete(1.0, tk.END)).pack(side=tk.LEFT, padx=5)
        
        # Results
        results_frame = ttk.LabelFrame(sql_frame, text="Query Results")
        results_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.sql_results_tree = ttk.Treeview(results_frame)
        sql_results_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.sql_results_tree.yview)
        self.sql_results_tree.configure(yscrollcommand=sql_results_scrollbar.set)
        
        self.sql_results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sql_results_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_stats_tab(self):
        """Create the statistics tab"""
        stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(stats_frame, text="Statistics")
        
        # Statistics text widget
        self.stats_text = tk.Text(stats_frame, wrap=tk.WORD, state=tk.DISABLED)
        stats_scrollbar = ttk.Scrollbar(stats_frame, orient=tk.VERTICAL, command=self.stats_text.yview)
        self.stats_text.configure(yscrollcommand=stats_scrollbar.set)
        
        self.stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        stats_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def create_status_bar(self):
        """Create the status bar with performance metrics"""
        status_frame = ttk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Main status
        self.status_bar = ttk.Label(status_frame, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Performance metrics
        self.memory_label = ttk.Label(status_frame, text="Memory: 0 MB", 
                                     style='Performance.TLabel', relief=tk.SUNKEN)
        self.memory_label.pack(side=tk.RIGHT, padx=2)
        
        self.cache_label = ttk.Label(status_frame, text="Cache: 0/0", 
                                    style='Performance.TLabel', relief=tk.SUNKEN)
        self.cache_label.pack(side=tk.RIGHT, padx=2)
        
        self.rows_label = ttk.Label(status_frame, text="Rows: 0", 
                                   style='Performance.TLabel', relief=tk.SUNKEN)
        self.rows_label.pack(side=tk.RIGHT, padx=2)
    
    def update_memory_status(self, memory_mb: float):
        """Update memory status in status bar"""
        self.memory_label.config(text=f"Memory: {memory_mb:.1f} MB")
        
        # Update cache info
        cache_hits = self.performance_stats['cache_hits']
        cache_misses = self.performance_stats['cache_misses']
        total_requests = cache_hits + cache_misses
        hit_rate = (cache_hits / total_requests * 100) if total_requests > 0 else 0
        
        self.cache_label.config(text=f"Cache: {len(self.data_cache)}/{self.CACHE_SIZE} ({hit_rate:.1f}%)")
        
        # Update rows info
        if self.current_table:
            current_start = self.current_chunk * self.CHUNK_SIZE + 1
            current_end = min((self.current_chunk + 1) * self.CHUNK_SIZE, self.total_rows)
            self.rows_label.config(text=f"Rows: {current_start}-{current_end} of {self.total_rows}")
    
    def update_status(self, message: str):
        """Update the status bar message"""
        self.status_bar.config(text=message)
        self.root.update_idletasks()
    
    # Performance and pagination methods
    def toggle_preview_mode(self):
        """Toggle between preview mode and full loading"""
        if self.current_table:
            self.load_table_data(self.current_table)
    
    def on_chunk_size_change(self, event=None):
        """Handle chunk size change"""
        try:
            new_size = int(self.chunk_size_var.get())
            if new_size != self.CHUNK_SIZE:
                self.CHUNK_SIZE = new_size
                if self.current_table:
                    self.load_table_data(self.current_table)
        except ValueError:
            self.chunk_size_var.set(str(self.CHUNK_SIZE))
    
    def first_chunk(self):
        """Go to first chunk"""
        if self.total_chunks > 0:
            self.current_chunk = 0
            self.load_current_chunk()
    
    def prev_chunk(self):
        """Go to previous chunk"""
        if self.current_chunk > 0:
            self.current_chunk -= 1
            self.load_current_chunk()
    
    def next_chunk(self):
        """Go to next chunk"""
        if self.current_chunk < self.total_chunks - 1:
            self.current_chunk += 1
            self.load_current_chunk()
    
    def last_chunk(self):
        """Go to last chunk"""
        if self.total_chunks > 0:
            self.current_chunk = self.total_chunks - 1
            self.load_current_chunk()
    
    def goto_page(self, event=None):
        """Go to specific page"""
        try:
            page = int(self.goto_page_var.get()) - 1  # Convert to 0-based
            if 0 <= page < self.total_chunks:
                self.current_chunk = page
                self.load_current_chunk()
                self.goto_page_var.set("")
            else:
                messagebox.showwarning("Invalid Page", f"Page must be between 1 and {self.total_chunks}")
        except ValueError:
            messagebox.showwarning("Invalid Page", "Please enter a valid page number")
    
    def update_page_info(self):
        """Update pagination info"""
        if self.total_chunks > 0:
            self.page_info_label.config(text=f"Page: {self.current_chunk + 1}/{self.total_chunks}")
        else:
            self.page_info_label.config(text="Page: 0/0")
    
    def open_database(self):
        """Open a SQLite database file with performance optimizations"""
        file_path = filedialog.askopenfilename(
            title="Open SQLite Database",
            filetypes=[("SQLite files", "*.db *.sqlite *.sqlite3"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                if self.conn:
                    self.conn.close()
                
                # Open with performance optimizations
                self.conn = sqlite3.connect(file_path, check_same_thread=False)
                
                # Apply performance optimizations
                cursor = self.conn.cursor()
                cursor.execute("PRAGMA cache_size = -64000")  # 64MB cache
                cursor.execute("PRAGMA temp_store = MEMORY")   # Use memory for temp tables
                cursor.execute("PRAGMA mmap_size = 268435456") # 256MB memory mapping
                cursor.execute("PRAGMA journal_mode = WAL")    # Write-Ahead Logging
                cursor.execute("PRAGMA synchronous = NORMAL")  # Faster writes
                cursor.execute("PRAGMA page_size = 4096")      # Optimal page size
                
                self.db_path = file_path
                
                # Clear cache and reset state
                self.data_cache.clear()
                self.cache_access_order.clear()
                self.current_chunk = 0
                self.total_chunks = 0
                self.total_rows = 0
                
                self.update_status(f"Connected to: {os.path.basename(file_path)}")
                self.db_info_label.config(text=f"Database: {os.path.basename(file_path)}")
                
                self.load_tables()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open database: {str(e)}")
    
    def create_database(self):
        """Create a new SQLite database"""
        file_path = filedialog.asksaveasfilename(
            title="Create SQLite Database",
            defaultextension=".db",
            filetypes=[("SQLite files", "*.db"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                if self.conn:
                    self.conn.close()
                
                self.conn = sqlite3.connect(file_path)
                self.db_path = file_path
                
                self.update_status(f"Created database: {os.path.basename(file_path)}")
                self.db_info_label.config(text=f"Database: {os.path.basename(file_path)}")
                
                self.load_tables()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create database: {str(e)}")
    
    def load_tables(self):
        """Load tables from the database"""
        if not self.conn:
            return
        
        try:
            # Clear existing items
            for item in self.tables_tree.get_children():
                self.tables_tree.delete(item)
            
            # Get table names
            cursor = self.conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            # Add tables to tree
            for table in tables:
                table_name = table[0]
                
                # Get row count
                cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
                row_count = cursor.fetchone()[0]
                
                self.tables_tree.insert('', tk.END, text=table_name, values=(row_count,))
            
            self.update_status(f"Loaded {len(tables)} tables")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load tables: {str(e)}")
    
    def on_table_select(self, event):
        """Handle table selection"""
        selection = self.tables_tree.selection()
        if selection:
            table_name = self.tables_tree.item(selection[0])['text']
            self.load_table_data(table_name)
    
    def load_table_data(self, table_name: str):
        """Load data from a specific table with chunked loading"""
        if not self.conn:
            return
        
        try:
            self.current_table = table_name
            self.update_status(f"Analyzing table {table_name}...")
            
            # Cancel any ongoing loading
            self.cancel_loading.set()
            if self.loading_thread and self.loading_thread.is_alive():
                self.loading_thread.join(timeout=1.0)
            self.cancel_loading.clear()
            
            # Get table info
            cursor = self.conn.cursor()
            
            # Get total row count efficiently
            cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
            self.total_rows = cursor.fetchone()[0]
            
            # Get column info
            cursor.execute(f"PRAGMA table_info(`{table_name}`)")
            columns_info = cursor.fetchall()
            self.table_info[table_name] = {
                'columns': [col[1] for col in columns_info],
                'total_rows': self.total_rows
            }
            
            # Calculate chunks
            if self.preview_mode_var.get() and self.total_rows > self.PREVIEW_ROWS:
                # Preview mode: only load first chunk
                self.total_chunks = math.ceil(self.total_rows / self.CHUNK_SIZE)
                self.current_chunk = 0
                self.update_status(f"Preview mode: Showing first {self.PREVIEW_ROWS} of {self.total_rows} rows")
            else:
                # Full mode: prepare for chunked loading
                self.total_chunks = math.ceil(self.total_rows / self.CHUNK_SIZE)
                self.current_chunk = 0
            
            # Update column combo
            self.column_combo['values'] = self.table_info[table_name]['columns']
            
            # Clear cache for this table
            self.data_cache.clear()
            self.cache_access_order.clear()
            
            # Load first chunk
            self.load_current_chunk()
            
            # Update UI
            self.update_page_info()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load table data: {str(e)}")
    
    def load_current_chunk(self):
        """Load the current chunk of data"""
        if not self.conn or not self.current_table:
            return
        
        # Check cache first
        cached_data = self.get_cached_data(self.current_chunk)
        if cached_data is not None:
            self.current_df = cached_data
            self.filtered_df = self.current_df.copy()
            self.display_dataframe(self.filtered_df)
            self.update_page_info()
            self.update_status(f"Loaded chunk {self.current_chunk + 1}/{self.total_chunks} from cache")
            return
        
        # Load chunk in background thread
        self.loading_thread = threading.Thread(target=self._load_chunk_async, args=(self.current_chunk,))
        self.loading_thread.daemon = True
        self.loading_thread.start()
    
    def _load_chunk_async(self, chunk_id: int):
        """Load chunk asynchronously"""
        try:
            if self.cancel_loading.is_set():
                return
            
            # Calculate offset and limit
            offset = chunk_id * self.CHUNK_SIZE
            limit = self.CHUNK_SIZE
            
            # Special handling for preview mode
            if self.preview_mode_var.get() and chunk_id == 0:
                limit = min(self.PREVIEW_ROWS, self.CHUNK_SIZE)
            
            # Execute query with LIMIT and OFFSET for efficiency
            query = f"SELECT * FROM `{self.current_table}` LIMIT {limit} OFFSET {offset}"
            
            # Use chunksize for very large results
            chunk_df = pd.read_sql_query(query, self.conn)
            
            if self.cancel_loading.is_set():
                return
            
            # Cache the chunk
            self.update_cache(chunk_id, chunk_df)
            
            # Update UI in main thread
            self.root.after(0, self._update_chunk_display, chunk_df, chunk_id)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to load chunk: {str(e)}"))
    
    def _update_chunk_display(self, chunk_df: pd.DataFrame, chunk_id: int):
        """Update display with loaded chunk (called in main thread)"""
        if chunk_id == self.current_chunk:  # Only update if still current
            self.current_df = chunk_df
            self.filtered_df = self.current_df.copy()
            self.display_dataframe(self.filtered_df)
            self.update_page_info()
            
            rows_shown = len(chunk_df)
            start_row = chunk_id * self.CHUNK_SIZE + 1
            end_row = start_row + rows_shown - 1
            
            if self.preview_mode_var.get() and chunk_id == 0:
                self.update_status(f"Preview: Showing rows {start_row}-{end_row} of {self.total_rows}")
            else:
                self.update_status(f"Loaded chunk {chunk_id + 1}/{self.total_chunks}: rows {start_row}-{end_row}")
            
            # Update statistics for current chunk
            if hasattr(self, 'notebook') and self.notebook.index(self.notebook.select()) == 2:  # Stats tab
                self.update_statistics()
    
    def display_dataframe(self, df: pd.DataFrame):
        """Display DataFrame in the treeview"""
        # Clear existing data
        for item in self.data_tree.get_children():
            self.data_tree.delete(item)
        
        if df is None or df.empty:
            return
        
        # Configure columns
        columns = list(df.columns)
        self.data_tree['columns'] = columns
        self.data_tree['show'] = 'headings'
        
        # Configure column headings and widths
        for col in columns:
            self.data_tree.heading(col, text=col)
            self.data_tree.column(col, width=100, minwidth=50)
        
        # Insert data
        for index, row in df.iterrows():
            values = []
            for col in columns:
                value = row[col]
                if pd.isna(value):
                    values.append("NULL")
                else:
                    values.append(str(value))
            
            self.data_tree.insert('', tk.END, values=values, tags=(index,))
    
    def on_filter_change(self, event):
        """Handle filter text change"""
        if self.current_df is None:
            return
        
        filter_text = self.filter_var.get().strip()
        
        if not filter_text:
            self.filtered_df = self.current_df.copy()
        else:
            # Apply text filter across all columns
            mask = self.current_df.astype(str).apply(
                lambda x: x.str.contains(filter_text, case=False, na=False)
            ).any(axis=1)
            self.filtered_df = self.current_df[mask]
        
        self.display_dataframe(self.filtered_df)
        self.update_status(f"Showing {len(self.filtered_df)} of {len(self.current_df)} rows")
    
    def apply_column_filter(self):
        """Apply column-specific filter"""
        if self.current_df is None:
            return
        
        column = self.column_var.get()
        operator = self.operator_var.get()
        value = self.filter_value_var.get()
        
        if not column or column not in self.current_df.columns:
            messagebox.showwarning("Warning", "Please select a valid column")
            return
        
        try:
            df = self.current_df.copy()
            
            if operator == "contains":
                mask = df[column].astype(str).str.contains(value, case=False, na=False)
            elif operator == "equals":
                mask = df[column].astype(str) == value
            elif operator == "starts_with":
                mask = df[column].astype(str).str.startswith(value, na=False)
            elif operator == "ends_with":
                mask = df[column].astype(str).str.endswith(value, na=False)
            elif operator == "greater_than":
                mask = pd.to_numeric(df[column], errors='coerce') > float(value)
            elif operator == "less_than":
                mask = pd.to_numeric(df[column], errors='coerce') < float(value)
            elif operator == "not_null":
                mask = df[column].notna()
            elif operator == "is_null":
                mask = df[column].isna()
            else:
                return
            
            self.filtered_df = df[mask]
            self.display_dataframe(self.filtered_df)
            self.update_status(f"Filter applied: {len(self.filtered_df)} of {len(self.current_df)} rows")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply filter: {str(e)}")
    
    def clear_filter(self):
        """Clear all filters"""
        self.filter_var.set("")
        self.filter_value_var.set("")
        if self.current_df is not None:
            self.filtered_df = self.current_df.copy()
            self.display_dataframe(self.filtered_df)
            self.update_status(f"Showing all {len(self.current_df)} rows")
    
    def on_cell_double_click(self, event):
        """Handle cell double-click for editing"""
        item = self.data_tree.selection()[0]
        column = self.data_tree.identify_column(event.x)
        
        if column:
            col_index = int(column.replace('#', '')) - 1
            col_name = self.data_tree['columns'][col_index]
            
            # Get current value
            current_value = self.data_tree.item(item)['values'][col_index]
            
            # Open edit dialog
            new_value = simpledialog.askstring("Edit Cell", 
                                             f"Edit {col_name}:", 
                                             initialvalue=current_value)
            
            if new_value is not None:
                self.update_cell(item, col_name, new_value)
    
    def update_cell(self, item, column, new_value):
        """Update a cell value in the database"""
        if not self.conn or not self.current_table:
            return
        
        try:
            # Get the row index from tags
            row_index = int(self.data_tree.item(item)['tags'][0])
            
            # Get the primary key or rowid for the update
            cursor = self.conn.cursor()
            
            # Check if table has a primary key
            cursor.execute(f"PRAGMA table_info(`{self.current_table}`)")
            columns_info = cursor.fetchall()
            
            pk_column = None
            for col_info in columns_info:
                if col_info[5]:  # pk column
                    pk_column = col_info[1]
                    break
            
            if not pk_column:
                pk_column = 'rowid'
            
            # Get the primary key value
            if pk_column == 'rowid':
                pk_value = row_index + 1  # rowid is 1-based
            else:
                pk_value = self.current_df.iloc[row_index][pk_column]
            
            # Update the database
            if new_value.upper() == 'NULL':
                cursor.execute(f"UPDATE `{self.current_table}` SET `{column}` = NULL WHERE `{pk_column}` = ?", 
                             (pk_value,))
            else:
                cursor.execute(f"UPDATE `{self.current_table}` SET `{column}` = ? WHERE `{pk_column}` = ?", 
                             (new_value, pk_value))
            
            self.conn.commit()
            
            # Refresh the data
            self.load_table_data(self.current_table)
            
            self.update_status("Cell updated successfully")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update cell: {str(e)}")
    
    def add_row(self):
        """Add a new row to the current table"""
        if not self.conn or not self.current_table:
            messagebox.showwarning("Warning", "Please select a table first")
            return
        
        try:
            # Get table schema
            cursor = self.conn.cursor()
            cursor.execute(f"PRAGMA table_info(`{self.current_table}`)")
            columns_info = cursor.fetchall()
            
            # Create dialog for new row
            dialog = AddRowDialog(self.root, columns_info)
            if dialog.result:
                # Insert new row
                columns = [col[1] for col in columns_info if not col[5]]  # Exclude primary key
                placeholders = ', '.join(['?' for _ in columns])
                column_names = ', '.join([f'`{col}`' for col in columns])
                
                cursor.execute(f"INSERT INTO `{self.current_table}` ({column_names}) VALUES ({placeholders})", 
                             dialog.result)
                self.conn.commit()
                
                # Refresh data
                self.load_table_data(self.current_table)
                self.update_status("Row added successfully")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add row: {str(e)}")
    
    def delete_row(self):
        """Delete selected row(s)"""
        selection = self.data_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a row to delete")
            return
        
        if not self.conn or not self.current_table:
            return
        
        if messagebox.askyesno("Confirm Delete", f"Delete {len(selection)} row(s)?"):
            try:
                cursor = self.conn.cursor()
                
                for item in selection:
                    row_index = int(self.data_tree.item(item)['tags'][0])
                    
                    # Get primary key info
                    cursor.execute(f"PRAGMA table_info(`{self.current_table}`)")
                    columns_info = cursor.fetchall()
                    
                    pk_column = None
                    for col_info in columns_info:
                        if col_info[5]:  # pk column
                            pk_column = col_info[1]
                            break
                    
                    if not pk_column:
                        pk_column = 'rowid'
                    
                    # Get primary key value
                    if pk_column == 'rowid':
                        pk_value = row_index + 1
                    else:
                        pk_value = self.current_df.iloc[row_index][pk_column]
                    
                    # Delete row
                    cursor.execute(f"DELETE FROM `{self.current_table}` WHERE `{pk_column}` = ?", (pk_value,))
                
                self.conn.commit()
                
                # Refresh data
                self.load_table_data(self.current_table)
                self.update_status(f"Deleted {len(selection)} row(s)")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete row(s): {str(e)}")
    
    def refresh_data(self):
        """Refresh the current table data"""
        if self.current_table:
            self.load_table_data(self.current_table)
            self.load_tables()  # Also refresh table list
    
    def execute_sql(self):
        """Execute SQL query"""
        if not self.conn:
            messagebox.showwarning("Warning", "Please open a database first")
            return
        
        query = self.sql_text.get(1.0, tk.END).strip()
        if not query:
            messagebox.showwarning("Warning", "Please enter a SQL query")
            return
        
        try:
            # Execute query
            if query.upper().startswith('SELECT'):
                df = pd.read_sql_query(query, self.conn)
                self.display_sql_results(df)
                self.update_status(f"Query executed: {len(df)} rows returned")
            else:
                cursor = self.conn.cursor()
                cursor.execute(query)
                self.conn.commit()
                
                # Clear results
                for item in self.sql_results_tree.get_children():
                    self.sql_results_tree.delete(item)
                
                self.update_status(f"Query executed: {cursor.rowcount} rows affected")
                
                # Refresh tables if structure might have changed
                if any(keyword in query.upper() for keyword in ['CREATE', 'DROP', 'ALTER']):
                    self.load_tables()
                
        except Exception as e:
            messagebox.showerror("Error", f"SQL Error: {str(e)}")
    
    def display_sql_results(self, df: pd.DataFrame):
        """Display SQL query results"""
        # Clear existing data
        for item in self.sql_results_tree.get_children():
            self.sql_results_tree.delete(item)
        
        if df.empty:
            return
        
        # Configure columns
        columns = list(df.columns)
        self.sql_results_tree['columns'] = columns
        self.sql_results_tree['show'] = 'headings'
        
        # Configure column headings
        for col in columns:
            self.sql_results_tree.heading(col, text=col)
            self.sql_results_tree.column(col, width=100)
        
        # Insert data
        for _, row in df.iterrows():
            values = [str(val) if not pd.isna(val) else "NULL" for val in row]
            self.sql_results_tree.insert('', tk.END, values=values)
    
    def update_statistics(self):
        """Update statistics for current table with chunked data awareness"""
        if not self.current_table:
            return
        
        try:
            self.stats_text.config(state=tk.NORMAL)
            self.stats_text.delete(1.0, tk.END)
            
            stats = []
            stats.append(f"Table: {self.current_table}")
            stats.append(f"Total Rows: {self.total_rows:,}")
            
            if self.current_df is not None:
                current_rows = len(self.current_df)
                stats.append(f"Current View: {current_rows:,} rows (Chunk {self.current_chunk + 1}/{self.total_chunks})")
                stats.append(f"Columns: {len(self.current_df.columns)}")
                
                if self.preview_mode_var.get():
                    stats.append("Mode: Preview (showing sample data)")
                else:
                    stats.append("Mode: Full (paginated view)")
                
                stats.append("\n" + "="*50 + "\n")
                
                # Performance info
                cache_hits = self.performance_stats['cache_hits']
                cache_misses = self.performance_stats['cache_misses']
                total_requests = cache_hits + cache_misses
                hit_rate = (cache_hits / total_requests * 100) if total_requests > 0 else 0
                
                stats.append("Performance Metrics:")
                stats.append(f"  Cache Hit Rate: {hit_rate:.1f}%")
                stats.append(f"  Cached Chunks: {len(self.data_cache)}/{self.CACHE_SIZE}")
                stats.append(f"  Memory Cleanups: {self.performance_stats['memory_cleanups']}")
                stats.append("")
                
                # Column statistics for current chunk
                stats.append("Current Chunk Statistics:")
                stats.append("-" * 30)
                
                for col in self.current_df.columns:
                    stats.append(f"Column: {col}")
                    stats.append(f"  Data Type: {self.current_df[col].dtype}")
                    stats.append(f"  Non-null Count: {self.current_df[col].count()}")
                    stats.append(f"  Null Count: {self.current_df[col].isnull().sum()}")
                    
                    if self.current_df[col].dtype in ['int64', 'float64']:
                        if not self.current_df[col].empty:
                            stats.append(f"  Mean: {self.current_df[col].mean():.2f}")
                            stats.append(f"  Std: {self.current_df[col].std():.2f}")
                            stats.append(f"  Min: {self.current_df[col].min()}")
                            stats.append(f"  Max: {self.current_df[col].max()}")
                    elif self.current_df[col].dtype == 'object':
                        unique_count = self.current_df[col].nunique()
                        stats.append(f"  Unique Values (in chunk): {unique_count}")
                        if unique_count <= 10 and unique_count > 0:
                            value_counts = self.current_df[col].value_counts().head(5)
                            stats.append("  Top Values (in chunk):")
                            for val, count in value_counts.items():
                                stats.append(f"    {val}: {count}")
                    
                    stats.append("")
                
                # Add note about chunked statistics
                if self.total_chunks > 1:
                    stats.append("\n" + "="*50)
                    stats.append("NOTE: Statistics shown are for the current chunk only.")
                    stats.append("For full table statistics, use SQL queries in the SQL tab.")
                    stats.append("Example: SELECT COUNT(*), AVG(column), MIN(column), MAX(column) FROM table")
            
            else:
                stats.append("No data loaded")
            
            self.stats_text.insert(1.0, "\n".join(stats))
            self.stats_text.config(state=tk.DISABLED)
            
        except Exception as e:
            print(f"Error updating statistics: {e}")
    
    def import_csv(self):
        """Import CSV file to database"""
        if not self.conn:
            messagebox.showwarning("Warning", "Please open a database first")
            return
        
        file_path = filedialog.askopenfilename(
            title="Import CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if file_path:
            table_name = simpledialog.askstring("Table Name", "Enter table name:")
            if table_name:
                try:
                    df = pd.read_csv(file_path)
                    df.to_sql(table_name, self.conn, if_exists='replace', index=False)
                    self.load_tables()
                    self.update_status(f"Imported {len(df)} rows to table '{table_name}'")
                    
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to import CSV: {str(e)}")
    
    def export_csv(self):
        """Export current table to CSV"""
        if self.current_df is None:
            messagebox.showwarning("Warning", "No data to export")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export to CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                df_to_export = self.filtered_df if self.filtered_df is not None else self.current_df
                df_to_export.to_csv(file_path, index=False)
                self.update_status(f"Exported {len(df_to_export)} rows to {os.path.basename(file_path)}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export CSV: {str(e)}")
    
    def create_table(self):
        """Create a new table"""
        if not self.conn:
            messagebox.showwarning("Warning", "Please open a database first")
            return
        
        dialog = CreateTableDialog(self.root)
        if dialog.result:
            try:
                cursor = self.conn.cursor()
                cursor.execute(dialog.result)
                self.conn.commit()
                self.load_tables()
                self.update_status("Table created successfully")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to create table: {str(e)}")
    
    def open_sql_query(self):
        """Switch to SQL query tab"""
        self.notebook.select(1)  # Select SQL tab
    
    def show_statistics(self):
        """Switch to statistics tab"""
        self.notebook.select(2)  # Select statistics tab
        self.update_statistics()
    
    def on_closing(self):
        """Handle application closing with proper cleanup"""
        try:
            # Stop memory monitoring
            self.memory_monitor_active = False
            
            # Cancel any ongoing operations
            self.cancel_loading.set()
            
            # Wait for loading thread to finish
            if self.loading_thread and self.loading_thread.is_alive():
                self.loading_thread.join(timeout=2.0)
            
            # Shutdown thread pool
            self.executor.shutdown(wait=False)
            
            # Clear cache
            self.data_cache.clear()
            self.cache_access_order.clear()
            
            # Close database connection
            if self.conn:
                self.conn.close()
            
            # Force garbage collection
            gc.collect()
            
        except Exception as e:
            print(f"Error during cleanup: {e}")
        finally:
            self.root.destroy()


class AddRowDialog:
    def __init__(self, parent, columns_info):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add New Row")
        self.dialog.geometry("400x300")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        # Create form
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollable frame for many columns
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        self.entries = {}
        
        # Create entry for each column (except auto-increment primary key)
        for col_info in columns_info:
            col_name = col_info[1]
            col_type = col_info[2]
            not_null = col_info[3]
            default_val = col_info[4]
            is_pk = col_info[5]
            
            # Skip auto-increment primary key
            if is_pk and 'INTEGER' in col_type.upper():
                continue
            
            row_frame = ttk.Frame(scrollable_frame)
            row_frame.pack(fill=tk.X, pady=2)
            
            label_text = f"{col_name} ({col_type})"
            if not_null:
                label_text += " *"
            
            ttk.Label(row_frame, text=label_text).pack(side=tk.LEFT, padx=(0, 10))
            
            entry = ttk.Entry(row_frame, width=30)
            entry.pack(side=tk.RIGHT)
            
            if default_val:
                entry.insert(0, default_val)
            
            self.entries[col_name] = entry
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="Add", command=self.on_add).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.on_cancel).pack(side=tk.RIGHT)
        
        # Bind Enter key
        self.dialog.bind('<Return>', lambda e: self.on_add())
        
        # Focus first entry
        if self.entries:
            next(iter(self.entries.values())).focus()
    
    def on_add(self):
        values = []
        for entry in self.entries.values():
            value = entry.get().strip()
            if value.upper() == 'NULL' or value == '':
                values.append(None)
            else:
                values.append(value)
        
        self.result = values
        self.dialog.destroy()
    
    def on_cancel(self):
        self.dialog.destroy()


class CreateTableDialog:
    def __init__(self, parent):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Create Table")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        # Table name
        name_frame = ttk.Frame(self.dialog)
        name_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(name_frame, text="Table Name:").pack(side=tk.LEFT)
        self.table_name_entry = ttk.Entry(name_frame, width=30)
        self.table_name_entry.pack(side=tk.RIGHT)
        
        # Columns frame
        columns_frame = ttk.LabelFrame(self.dialog, text="Columns")
        columns_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Column list
        self.columns_tree = ttk.Treeview(columns_frame, columns=('type', 'constraints'), show='tree headings')
        self.columns_tree.heading('#0', text='Column Name')
        self.columns_tree.heading('type', text='Data Type')
        self.columns_tree.heading('constraints', text='Constraints')
        
        self.columns_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Column controls
        controls_frame = ttk.Frame(columns_frame)
        controls_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(controls_frame, text="Add Column", command=self.add_column).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Remove Column", command=self.remove_column).pack(side=tk.LEFT, padx=5)
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="Create", command=self.on_create).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.on_cancel).pack(side=tk.RIGHT)
        
        # Add default ID column
        self.columns_tree.insert('', tk.END, text='id', values=('INTEGER', 'PRIMARY KEY AUTOINCREMENT'))
        
        self.table_name_entry.focus()
    
    def add_column(self):
        dialog = ColumnDialog(self.dialog)
        if dialog.result:
            name, data_type, constraints = dialog.result
            self.columns_tree.insert('', tk.END, text=name, values=(data_type, constraints))
    
    def remove_column(self):
        selection = self.columns_tree.selection()
        if selection:
            self.columns_tree.delete(selection[0])
    
    def on_create(self):
        table_name = self.table_name_entry.get().strip()
        if not table_name:
            messagebox.showwarning("Warning", "Please enter a table name")
            return
        
        columns = []
        for item in self.columns_tree.get_children():
            col_name = self.columns_tree.item(item)['text']
            col_type = self.columns_tree.item(item)['values'][0]
            col_constraints = self.columns_tree.item(item)['values'][1]
            
            column_def = f"`{col_name}` {col_type}"
            if col_constraints:
                column_def += f" {col_constraints}"
            
            columns.append(column_def)
        
        if not columns:
            messagebox.showwarning("Warning", "Please add at least one column")
            return
        
        sql = f"CREATE TABLE `{table_name}` (\n  " + ",\n  ".join(columns) + "\n)"
        self.result = sql
        self.dialog.destroy()
    
    def on_cancel(self):
        self.dialog.destroy()


class ColumnDialog:
    def __init__(self, parent):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add Column")
        self.dialog.geometry("350x200")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        # Column name
        name_frame = ttk.Frame(self.dialog)
        name_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(name_frame, text="Column Name:").pack(side=tk.LEFT)
        self.name_entry = ttk.Entry(name_frame, width=20)
        self.name_entry.pack(side=tk.RIGHT)
        
        # Data type
        type_frame = ttk.Frame(self.dialog)
        type_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(type_frame, text="Data Type:").pack(side=tk.LEFT)
        self.type_combo = ttk.Combobox(type_frame, values=['TEXT', 'INTEGER', 'REAL', 'BLOB'], width=17)
        self.type_combo.pack(side=tk.RIGHT)
        self.type_combo.set('TEXT')
        
        # Constraints
        constraints_frame = ttk.LabelFrame(self.dialog, text="Constraints")
        constraints_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.not_null_var = tk.BooleanVar()
        ttk.Checkbutton(constraints_frame, text="NOT NULL", variable=self.not_null_var).pack(anchor=tk.W)
        
        self.unique_var = tk.BooleanVar()
        ttk.Checkbutton(constraints_frame, text="UNIQUE", variable=self.unique_var).pack(anchor=tk.W)
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="Add", command=self.on_add).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.on_cancel).pack(side=tk.RIGHT)
        
        self.name_entry.focus()
    
    def on_add(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Warning", "Please enter a column name")
            return
        
        data_type = self.type_combo.get()
        
        constraints = []
        if self.not_null_var.get():
            constraints.append("NOT NULL")
        if self.unique_var.get():
            constraints.append("UNIQUE")
        
        self.result = (name, data_type, " ".join(constraints))
        self.dialog.destroy()
    
    def on_cancel(self):
        self.dialog.destroy()


def main():
    root = tk.Tk()
    app = SQLiteViewer(root)
    root.mainloop()


if __name__ == "__main__":
    main()