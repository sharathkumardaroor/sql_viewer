# SQLite Viewer & Editor

A powerful GUI application for viewing, editing, and filtering SQLite databases with pandas DataFrame integration.

## Features

### Database Operations
- **Open/Create SQLite databases** - Support for .db, .sqlite, .sqlite3 files
- **Table management** - View all tables with row counts
- **Import/Export CSV** - Easy data import/export functionality
- **Create new tables** - Interactive table creation with column definitions

### Data Viewing & Editing
- **Powerful filtering** - Multiple filter types including:
  - Text search across all columns
  - Column-specific filters (contains, equals, starts_with, ends_with, greater_than, less_than, not_null, is_null)
- **In-place editing** - Double-click cells to edit values directly
- **Row operations** - Add and delete rows with validation
- **Pandas integration** - Full DataFrame support for advanced data manipulation

### Advanced Features
- **SQL Query interface** - Execute custom SQL queries with results display
- **Data statistics** - Comprehensive statistics for each column including:
  - Data types and null counts
  - Numerical statistics (mean, std, min, max)
  - Categorical value counts
- **Multi-tab interface** - Organized workspace with Data View, SQL Query, and Statistics tabs
- **Responsive UI** - Modern interface with scrollable views and resizable panels

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python sqlite_viewer.py
```

## Usage

### Getting Started
1. **Open a database**: Use File → Open Database or click "Open DB" in the toolbar
2. **Create new database**: Use File → Create Database to start fresh
3. **Select a table**: Click on any table in the left panel to view its data

### Data Filtering
- **Quick filter**: Use the filter box in the toolbar for text search across all columns
- **Advanced filtering**: Use the column-specific filters in the Data View tab:
  - Select a column from the dropdown
  - Choose an operator (contains, equals, etc.)
  - Enter a filter value
  - Click "Apply Filter"

### Editing Data
- **Edit cells**: Double-click any cell to edit its value
- **Add rows**: Click "Add Row" button or use Edit → Add Row
- **Delete rows**: Select row(s) and click "Delete Row" or use Edit → Delete Row
- **Refresh**: Click "Refresh" to reload data from the database

### SQL Queries
1. Switch to the "SQL Query" tab
2. Enter your SQL query in the text area
3. Click "Execute Query" to run it
4. Results will appear in the results table below

### Statistics
- Switch to the "Statistics" tab to view detailed information about the current table
- Statistics include data types, null counts, and descriptive statistics for numerical columns

### Import/Export
- **Import CSV**: File → Import CSV to create a new table from CSV data
- **Export CSV**: File → Export to CSV to save current table/filtered data

## Keyboard Shortcuts
- **Enter**: Execute SQL query (when in SQL text area)
- **Double-click**: Edit cell value
- **Ctrl+R**: Refresh data (when implemented)

## Data Types Supported
- **TEXT**: String data
- **INTEGER**: Whole numbers
- **REAL**: Decimal numbers
- **BLOB**: Binary data
- **NULL**: Empty values

## Technical Details
- Built with Python tkinter for the GUI
- Uses pandas for data manipulation and filtering
- SQLite3 for database operations
- Supports large datasets with efficient filtering
- Thread-safe database operations

## Troubleshooting

### Common Issues
1. **Database locked**: Make sure no other application is using the database
2. **Import errors**: Ensure CSV files are properly formatted
3. **Memory issues**: For very large tables, use SQL queries to limit results

### Performance Tips
- Use column filters instead of loading entire large tables
- Create indexes on frequently filtered columns
- Use SQL queries for complex operations on large datasets

## Contributing
Feel free to submit issues and enhancement requests!