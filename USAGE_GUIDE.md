# SQLite Viewer & Editor - Complete Usage Guide

## Quick Start

1. **Launch the application:**
   ```bash
   python3 sqlite_viewer.py
   ```
   or
   ```bash
   python3 run_sqlite_viewer.py
   ```

2. **Open the sample database:**
   - Click "Open DB" in the toolbar
   - Select `sample_database.db`
   - Explore the pre-loaded data with customers, products, orders, and employees

## Interface Overview

### Left Panel - Database Structure
- **Database Info**: Shows the currently loaded database name
- **Tables List**: Displays all tables with row counts
- Click any table to load its data in the main view

### Right Panel - Tabbed Interface
- **Data View**: Browse and edit table data with filtering
- **SQL Query**: Execute custom SQL queries
- **Statistics**: View detailed statistics for the current table

### Toolbar
- **Open DB**: Open an existing SQLite database
- **Refresh**: Reload current data
- **Add Row**: Insert a new row into the current table
- **Delete Row**: Remove selected rows
- **Filter**: Quick text search across all columns
- **Clear Filter**: Remove all applied filters

## Data Viewing and Filtering

### Quick Text Filter
1. Type in the filter box in the toolbar
2. Press Enter or just start typing
3. Searches across all columns simultaneously
4. Case-insensitive search

### Advanced Column Filtering
1. In the Data View tab, select a column from the dropdown
2. Choose an operator:
   - **contains**: Text contains the value
   - **equals**: Exact match
   - **starts_with**: Text starts with the value
   - **ends_with**: Text ends with the value
   - **greater_than**: Numeric comparison (>)
   - **less_than**: Numeric comparison (<)
   - **not_null**: Show only non-empty values
   - **is_null**: Show only empty/NULL values
3. Enter the filter value
4. Click "Apply Filter"

### Filter Examples
- Find customers from "New York": Column=city, Operator=equals, Value=New York
- Find high-value orders: Column=total_amount, Operator=greater_than, Value=100
- Find products with missing descriptions: Column=description, Operator=is_null

## Data Editing

### Edit Individual Cells
1. Double-click any cell in the data view
2. Enter the new value in the dialog
3. Click OK to save changes
4. Use "NULL" (case-insensitive) to set a cell to NULL

### Add New Rows
1. Click "Add Row" button or use Edit → Add Row
2. Fill in the form with values for each column
3. Leave fields empty or type "NULL" for NULL values
4. Click "Add" to insert the row

### Delete Rows
1. Select one or more rows in the data view
2. Click "Delete Row" button or use Edit → Delete Row
3. Confirm the deletion
4. Rows are permanently removed from the database

## SQL Query Interface

### Writing Queries
1. Switch to the "SQL Query" tab
2. Type your SQL query in the text area
3. Click "Execute Query" to run it
4. Results appear in the table below

### Query Types Supported
- **SELECT**: View results in the results table
- **INSERT/UPDATE/DELETE**: Shows number of affected rows
- **CREATE/DROP/ALTER**: Modifies database structure

### Sample Queries
See `demo_queries.sql` for comprehensive examples including:
- Customer analysis and segmentation
- Sales trends and performance
- Product inventory management
- Employee statistics
- Data quality checks

## Statistics and Analysis

### Automatic Statistics
1. Select a table from the left panel
2. Switch to the "Statistics" tab
3. View comprehensive statistics including:
   - Table overview (rows, columns)
   - Column-by-column analysis
   - Data types and null counts
   - Numerical statistics (mean, std, min, max)
   - Categorical value distributions

### Understanding Statistics
- **Non-null Count**: Number of rows with data
- **Null Count**: Number of empty/missing values
- **Unique Values**: Number of distinct values (for text columns)
- **Top Values**: Most frequent values (for categorical data)
- **Mean/Std/Min/Max**: Statistical measures (for numerical data)

## Import and Export

### Import CSV Files
1. Use File → Import CSV
2. Select your CSV file
3. Enter a table name
4. Data is automatically imported with appropriate data types

### Export to CSV
1. Load a table or apply filters
2. Use File → Export to CSV
3. Choose save location
4. Current view (including filters) is exported

## Database Management

### Create New Database
1. Use File → Create Database
2. Choose location and filename
3. Start with an empty database
4. Use Tools → Create Table to add tables

### Create New Tables
1. Use Tools → Create Table
2. Enter table name
3. Add columns with:
   - Column name
   - Data type (TEXT, INTEGER, REAL, BLOB)
   - Constraints (NOT NULL, UNIQUE)
4. Click "Create" to add the table

## Advanced Features

### Pandas Integration
- All data is loaded into pandas DataFrames
- Powerful filtering and analysis capabilities
- Automatic data type detection
- Efficient handling of large datasets

### Data Types
- **TEXT**: String data, displayed as-is
- **INTEGER**: Whole numbers, supports mathematical operations
- **REAL**: Decimal numbers, supports mathematical operations
- **BLOB**: Binary data, displayed as text representation
- **NULL**: Empty values, displayed as "NULL"

### Performance Tips
1. **Large Tables**: Use SQL queries to limit results instead of loading entire tables
2. **Complex Filters**: Use SQL WHERE clauses for better performance
3. **Indexing**: Create indexes on frequently filtered columns
4. **Memory**: Close and reopen the application if working with very large datasets

## Keyboard Shortcuts and Tips

### Navigation
- **Double-click**: Edit cell value
- **Enter**: Execute SQL query (when in SQL text area)
- **Tab**: Navigate between interface elements

### Efficiency Tips
1. Use the quick filter for simple searches
2. Combine multiple filters for complex data exploration
3. Save frequently used queries in a text file
4. Use the statistics tab to understand your data before querying
5. Export filtered results for further analysis in other tools

## Troubleshooting

### Common Issues

**Database Locked Error**
- Close other applications using the database
- Ensure no other SQLite Viewer instances are open
- Check file permissions

**Import Errors**
- Verify CSV file format
- Check for special characters in column names
- Ensure consistent data types in columns

**Memory Issues**
- Use SQL queries to limit large result sets
- Close and reopen the application
- Consider using database views for complex queries

**Display Issues**
- Refresh the data view
- Check for very long text values that might affect display
- Use column filters to focus on specific data

### Performance Optimization

**For Large Databases:**
1. Create indexes on frequently queried columns
2. Use LIMIT clauses in SQL queries
3. Filter data before loading into the viewer
4. Consider database normalization for better performance

**For Complex Analysis:**
1. Use SQL queries instead of loading entire tables
2. Create views for frequently used complex queries
3. Export data to CSV for analysis in specialized tools
4. Use the statistics tab to understand data distribution

## Best Practices

### Data Management
1. **Backup**: Always backup your database before major changes
2. **Validation**: Use the statistics tab to check data quality
3. **Consistency**: Maintain consistent data formats and naming
4. **Documentation**: Keep notes about your database structure

### Query Writing
1. **Start Simple**: Begin with basic SELECT queries
2. **Test Incrementally**: Build complex queries step by step
3. **Use Comments**: Add comments to complex queries
4. **Save Queries**: Keep useful queries in the demo_queries.sql file

### Data Analysis Workflow
1. **Explore**: Use the table browser to understand your data
2. **Filter**: Apply filters to focus on relevant data
3. **Analyze**: Use statistics to identify patterns
4. **Query**: Write SQL for complex analysis
5. **Export**: Save results for further processing

This comprehensive guide should help you make the most of the SQLite Viewer & Editor. The application combines the power of SQL databases with the flexibility of pandas DataFrames to provide a robust data exploration and editing environment.