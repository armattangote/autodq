# Oracle Data Quality SQL Generator

A comprehensive tool to generate data quality validation SQLs for Oracle databases based on metadata analysis.

## Features

- 🔍 **Comprehensive Data Quality Checks**: Generates SQLs for multiple categories of data quality issues
- 📊 **Oracle Metadata Integration**: Uses Oracle system tables and statistics for accurate analysis
- 🎯 **Anomaly Detection**: Advanced statistical methods to detect outliers and unusual patterns
- 📋 **User-Friendly UI**: Clean Streamlit interface for easy configuration
- 💾 **Export Options**: Download generated SQLs and metadata as files

## Data Quality Categories

### 1. Table Level Checks
- Row count validation
- Duplicate row detection
- Data freshness checks

### 2. Column Level Checks
- Null value analysis
- String length validation
- Data type consistency

### 3. Data Integrity Checks
- Referential integrity validation
- Check constraint violations
- Foreign key constraints

### 4. Anomaly Detection
- Statistical outlier detection (Z-score method)
- Categorical data pattern analysis
- Unusual value frequency detection

### 5. Statistical Analysis
- Data distribution analysis
- Cardinality analysis
- Descriptive statistics

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
streamlit run autodq.py
```

## Usage

1. **Open the Application**: Navigate to the Streamlit app in your browser
2. **Configure Input**: 
   - Enter the Oracle schema name
   - Enter the table name to analyze
3. **Generate SQLs**: Click "Generate SQLs" button
4. **Review Results**: Browse through different categories of data quality checks
5. **Export**: Download SQLs or metadata as needed

## Oracle Metadata Tables Used

The tool leverages these Oracle system tables:
- `USER_TABLES` - Table-level statistics
- `USER_TAB_COLUMNS` - Column definitions
- `USER_TAB_COL_STATISTICS` - Column statistics
- `USER_CONSTRAINTS` - Constraint information
- `USER_CONS_COLUMNS` - Constraint column details

## Generated SQL Examples

### Row Count Validation
```sql
SELECT 
    COUNT(*) as actual_row_count,
    CASE 
        WHEN COUNT(*) = 0 THEN 'FAIL - Table is empty'
        WHEN COUNT(*) < 100 THEN 'WARN - Low row count'
        ELSE 'PASS'
    END as status
FROM HR.EMPLOYEES
```

### Null Value Analysis
```sql
SELECT 
    column_name,
    COUNT(*) as total_rows,
    COUNT(column_name) as non_null_count,
    COUNT(*) - COUNT(column_name) as null_count,
    ROUND((COUNT(*) - COUNT(column_name)) * 100.0 / COUNT(*), 2) as null_percentage
FROM HR.EMPLOYEES
-- Dynamic column analysis
```

### Statistical Outlier Detection
```sql
WITH stats AS (
    SELECT 
        AVG(salary) as mean_val,
        STDDEV(salary) as std_dev
    FROM HR.EMPLOYEES
)
SELECT 
    employee_id,
    salary,
    ABS(salary - mean_val) / std_dev as z_score
FROM HR.EMPLOYEES, stats
WHERE ABS(salary - mean_val) > 3 * std_dev
```

## Severity Levels

- **HIGH**: Critical issues that require immediate attention
- **MEDIUM**: Important issues that should be addressed
- **LOW**: Informational checks for monitoring

## Requirements

- Python 3.8+
- Oracle Database access
- Required Python packages (see requirements.txt)

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open source and available under the MIT License.
