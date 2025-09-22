import streamlit as st
import pandas as pd
from datetime import datetime
import json

class OracleDataQualityGenerator:
    def __init__(self):
        self.schema = None
        self.table_name = None
        self.column_info = None
        
    def get_metadata_queries(self):
        """Generate Oracle metadata queries to gather table and column information"""
        metadata_queries = {
            'table_info': f"""
                SELECT 
                    table_name,
                    num_rows,
                    blocks,
                    avg_row_len,
                    last_analyzed,
                    sample_size,
                    global_stats
                FROM user_tables 
                WHERE table_name = UPPER('{self.table_name}')
            """,
            
            'column_info': f"""
                SELECT 
                    column_name,
                    data_type,
                    data_length,
                    data_precision,
                    data_scale,
                    nullable,
                    data_default,
                    char_used,
                    char_length
                FROM user_tab_columns 
                WHERE table_name = UPPER('{self.table_name}')
                ORDER BY column_id
            """,
            
            'constraints': f"""
                SELECT 
                    constraint_name,
                    constraint_type,
                    column_name,
                    search_condition
                FROM user_cons_columns ucc
                JOIN user_constraints uc ON ucc.constraint_name = uc.constraint_name
                WHERE ucc.table_name = UPPER('{self.table_name}')
                ORDER BY ucc.position
            """,
            
            'statistics': f"""
                SELECT 
                    column_name,
                    num_distinct,
                    num_nulls,
                    num_buckets,
                    density,
                    low_value,
                    high_value,
                    last_analyzed
                FROM user_tab_col_statistics 
                WHERE table_name = UPPER('{self.table_name}')
            """
        }
        return metadata_queries
    
    def generate_data_quality_sqls(self):
        """Generate comprehensive data quality SQLs based on metadata"""
        if not self.schema or not self.table_name:
            return []
        
        sqls = []
        
        # Basic table-level checks
        sqls.extend(self._generate_table_level_checks())
        
        # Column-level checks
        sqls.extend(self._generate_column_level_checks())
        
        # Data integrity checks
        sqls.extend(self._generate_integrity_checks())
        
        # Anomaly detection
        sqls.extend(self._generate_anomaly_detection())
        
        # Statistical checks
        sqls.extend(self._generate_statistical_checks())
        
        return sqls
    
    def _generate_table_level_checks(self):
        """Generate table-level data quality checks"""
        sqls = []
        
        # Row count validation
        sqls.append({
            'category': 'Table Level',
            'check_name': 'Row Count Validation',
            'description': 'Check if table has expected number of rows',
            'sql': f"""
                SELECT 
                    COUNT(*) as actual_row_count,
                    CASE 
                        WHEN COUNT(*) = 0 THEN 'FAIL - Table is empty'
                        WHEN COUNT(*) < 100 THEN 'WARN - Low row count'
                        ELSE 'PASS'
                    END as status
                FROM {self.schema}.{self.table_name}
            """,
            'severity': 'HIGH'
        })
        
        # Duplicate detection
        sqls.append({
            'category': 'Table Level',
            'check_name': 'Duplicate Row Detection',
            'description': 'Find completely duplicate rows',
            'sql': f"""
                SELECT 
                    COUNT(*) as duplicate_count,
                    COUNT(*) - COUNT(DISTINCT *) as duplicate_rows
                FROM {self.schema}.{self.table_name}
            """,
            'severity': 'HIGH'
        })
        
        # Freshness check
        sqls.append({
            'category': 'Table Level',
            'check_name': 'Data Freshness Check',
            'description': 'Check when data was last updated (if timestamp columns exist)',
            'sql': f"""
                SELECT 
                    MAX(last_update_date) as last_update,
                    MIN(last_update_date) as first_update,
                    COUNT(*) as total_records,
                    CASE 
                        WHEN MAX(last_update_date) < SYSDATE - 1 THEN 'FAIL - Data is stale'
                        ELSE 'PASS'
                    END as status
                FROM {self.schema}.{self.table_name}
                WHERE last_update_date IS NOT NULL
            """,
            'severity': 'MEDIUM'
        })
        
        return sqls
    
    def _generate_column_level_checks(self):
        """Generate column-level data quality checks"""
        sqls = []
        
        # Null value checks
        sqls.append({
            'category': 'Column Level',
            'check_name': 'Null Value Analysis',
            'description': 'Check for null values in columns',
            'sql': f"""
                SELECT 
                    column_name,
                    COUNT(*) as total_rows,
                    COUNT(column_name) as non_null_count,
                    COUNT(*) - COUNT(column_name) as null_count,
                    ROUND((COUNT(*) - COUNT(column_name)) * 100.0 / COUNT(*), 2) as null_percentage,
                    CASE 
                        WHEN COUNT(*) - COUNT(column_name) = 0 THEN 'PASS - No nulls'
                        WHEN (COUNT(*) - COUNT(column_name)) * 100.0 / COUNT(*) > 50 THEN 'FAIL - High null percentage'
                        ELSE 'WARN - Some nulls present'
                    END as status
                FROM {self.schema}.{self.table_name}
                CROSS JOIN (
                    SELECT column_name FROM user_tab_columns 
                    WHERE table_name = UPPER('{self.table_name}')
                )
                GROUP BY column_name
                ORDER BY null_percentage DESC
            """,
            'severity': 'HIGH'
        })
        
        # String length validation
        sqls.append({
            'category': 'Column Level',
            'check_name': 'String Length Validation',
            'description': 'Check for strings exceeding defined length',
            'sql': f"""
                SELECT 
                    c.column_name,
                    c.data_length as defined_length,
                    MAX(LENGTH(c.column_name)) as max_actual_length,
                    MIN(LENGTH(c.column_name)) as min_actual_length,
                    AVG(LENGTH(c.column_name)) as avg_length,
                    CASE 
                        WHEN MAX(LENGTH(c.column_name)) > c.data_length THEN 'FAIL - Exceeds defined length'
                        ELSE 'PASS'
                    END as status
                FROM {self.schema}.{self.table_name} t
                CROSS JOIN (
                    SELECT column_name, data_length 
                    FROM user_tab_columns 
                    WHERE table_name = UPPER('{self.table_name}')
                    AND data_type IN ('VARCHAR2', 'CHAR', 'NVARCHAR2', 'NCHAR')
                ) c
                GROUP BY c.column_name, c.data_length
                ORDER BY max_actual_length DESC
            """,
            'severity': 'HIGH'
        })
        
        # Data type consistency
        sqls.append({
            'category': 'Column Level',
            'check_name': 'Data Type Consistency',
            'description': 'Check for data type inconsistencies',
            'sql': f"""
                SELECT 
                    c.column_name,
                    c.data_type as defined_type,
                    COUNT(*) as total_rows,
                    COUNT(CASE WHEN REGEXP_LIKE(c.column_name, '^[0-9]+$') THEN 1 END) as numeric_like,
                    COUNT(CASE WHEN REGEXP_LIKE(c.column_name, '^[0-9]{4}-[0-9]{2}-[0-9]{2}') THEN 1 END) as date_like,
                    COUNT(CASE WHEN c.column_name IS NULL THEN 1 END) as null_count
                FROM {self.schema}.{self.table_name} t
                CROSS JOIN (
                    SELECT column_name, data_type 
                    FROM user_tab_columns 
                    WHERE table_name = UPPER('{self.table_name}')
                ) c
                GROUP BY c.column_name, c.data_type
                ORDER BY c.column_name
            """,
            'severity': 'MEDIUM'
        })
        
        return sqls
    
    def _generate_integrity_checks(self):
        """Generate data integrity checks"""
        sqls = []
        
        # Referential integrity
        sqls.append({
            'category': 'Data Integrity',
            'check_name': 'Referential Integrity Check',
            'description': 'Check for orphaned records and referential integrity violations',
            'sql': f"""
                SELECT 
                    'Referential Integrity Check' as check_type,
                    'Check for foreign key violations manually' as description,
                    'Review foreign key constraints in user_constraints' as recommendation
                FROM DUAL
                WHERE EXISTS (
                    SELECT 1 FROM user_constraints 
                    WHERE table_name = UPPER('{self.table_name}')
                    AND constraint_type = 'R'
                )
            """,
            'severity': 'HIGH'
        })
        
        # Check constraint violations
        sqls.append({
            'category': 'Data Integrity',
            'check_name': 'Check Constraint Validation',
            'description': 'Validate check constraints',
            'sql': f"""
                SELECT 
                    uc.constraint_name,
                    uc.search_condition,
                    COUNT(*) as violation_count
                FROM {self.schema}.{self.table_name} t
                JOIN user_constraints uc ON uc.table_name = UPPER('{self.table_name}')
                WHERE uc.constraint_type = 'C'
                AND uc.search_condition IS NOT NULL
                -- Note: This is a simplified check. Full constraint validation requires dynamic SQL
                GROUP BY uc.constraint_name, uc.search_condition
            """,
            'severity': 'HIGH'
        })
        
        return sqls
    
    def _generate_anomaly_detection(self):
        """Generate anomaly detection SQLs"""
        sqls = []
        
        # Statistical outliers
        sqls.append({
            'category': 'Anomaly Detection',
            'check_name': 'Statistical Outlier Detection',
            'description': 'Detect statistical outliers using Z-score method',
            'sql': f"""
                WITH stats AS (
                    SELECT 
                        column_name,
                        AVG(TO_NUMBER(column_name)) as mean_val,
                        STDDEV(TO_NUMBER(column_name)) as std_dev
                    FROM {self.schema}.{self.table_name} t
                    CROSS JOIN (
                        SELECT column_name 
                        FROM user_tab_columns 
                        WHERE table_name = UPPER('{self.table_name}')
                        AND data_type IN ('NUMBER', 'INTEGER', 'FLOAT')
                    ) c
                    WHERE REGEXP_LIKE(column_name, '^-?[0-9]+\.?[0-9]*$')
                    GROUP BY column_name
                )
                SELECT 
                    s.column_name,
                    s.mean_val,
                    s.std_dev,
                    COUNT(*) as total_values,
                    COUNT(CASE WHEN ABS(TO_NUMBER(t.column_name) - s.mean_val) > 3 * s.std_dev THEN 1 END) as outlier_count,
                    ROUND(COUNT(CASE WHEN ABS(TO_NUMBER(t.column_name) - s.mean_val) > 3 * s.std_dev THEN 1 END) * 100.0 / COUNT(*), 2) as outlier_percentage
                FROM {self.schema}.{self.table_name} t
                CROSS JOIN stats s
                WHERE REGEXP_LIKE(t.column_name, '^-?[0-9]+\.?[0-9]*$')
                GROUP BY s.column_name, s.mean_val, s.std_dev
                HAVING COUNT(CASE WHEN ABS(TO_NUMBER(t.column_name) - s.mean_val) > 3 * s.std_dev THEN 1 END) > 0
                ORDER BY outlier_percentage DESC
            """,
            'severity': 'MEDIUM'
        })
        
        # Unusual patterns in categorical data
        sqls.append({
            'category': 'Anomaly Detection',
            'check_name': 'Categorical Data Pattern Analysis',
            'description': 'Detect unusual patterns in categorical columns',
            'sql': f"""
                SELECT 
                    c.column_name,
                    c.column_value,
                    c.value_count,
                    c.total_count,
                    ROUND(c.value_count * 100.0 / c.total_count, 2) as percentage,
                    CASE 
                        WHEN c.value_count * 100.0 / c.total_count > 90 THEN 'WARN - Highly dominant value'
                        WHEN c.value_count * 100.0 / c.total_count < 1 THEN 'WARN - Very rare value'
                        ELSE 'PASS'
                    END as status
                FROM (
                    SELECT 
                        column_name,
                        column_value,
                        COUNT(*) as value_count,
                        SUM(COUNT(*)) OVER (PARTITION BY column_name) as total_count
                    FROM {self.schema}.{self.table_name} t
                    CROSS JOIN (
                        SELECT column_name 
                        FROM user_tab_columns 
                        WHERE table_name = UPPER('{self.table_name}')
                        AND data_type IN ('VARCHAR2', 'CHAR')
                    ) c
                    GROUP BY column_name, column_value
                ) c
                ORDER BY c.column_name, c.percentage DESC
            """,
            'severity': 'LOW'
        })
        
        return sqls
    
    def _generate_statistical_checks(self):
        """Generate statistical data quality checks"""
        sqls = []
        
        # Data distribution analysis
        sqls.append({
            'category': 'Statistical Analysis',
            'check_name': 'Data Distribution Analysis',
            'description': 'Analyze data distribution for numeric columns',
            'sql': f"""
                SELECT 
                    c.column_name,
                    COUNT(*) as total_count,
                    MIN(TO_NUMBER(c.column_name)) as min_value,
                    MAX(TO_NUMBER(c.column_name)) as max_value,
                    AVG(TO_NUMBER(c.column_name)) as mean_value,
                    MEDIAN(TO_NUMBER(c.column_name)) as median_value,
                    STDDEV(TO_NUMBER(c.column_name)) as standard_deviation,
                    VARIANCE(TO_NUMBER(c.column_name)) as variance
                FROM {self.schema}.{self.table_name} t
                CROSS JOIN (
                    SELECT column_name 
                    FROM user_tab_columns 
                    WHERE table_name = UPPER('{self.table_name}')
                    AND data_type IN ('NUMBER', 'INTEGER', 'FLOAT')
                ) c
                WHERE REGEXP_LIKE(c.column_name, '^-?[0-9]+\.?[0-9]*$')
                GROUP BY c.column_name
                ORDER BY c.column_name
            """,
            'severity': 'LOW'
        })
        
        # Cardinality analysis
        sqls.append({
            'category': 'Statistical Analysis',
            'check_name': 'Cardinality Analysis',
            'description': 'Analyze cardinality of columns',
            'sql': f"""
                SELECT 
                    c.column_name,
                    COUNT(DISTINCT c.column_name) as distinct_values,
                    COUNT(*) as total_values,
                    ROUND(COUNT(DISTINCT c.column_name) * 100.0 / COUNT(*), 2) as cardinality_percentage,
                    CASE 
                        WHEN COUNT(DISTINCT c.column_name) = 1 THEN 'FAIL - No variation (constant)'
                        WHEN COUNT(DISTINCT c.column_name) = COUNT(*) THEN 'INFO - High cardinality (potential key)'
                        WHEN COUNT(DISTINCT c.column_name) * 100.0 / COUNT(*) < 5 THEN 'WARN - Low cardinality'
                        ELSE 'PASS'
                    END as status
                FROM {self.schema}.{self.table_name} t
                CROSS JOIN (
                    SELECT column_name 
                    FROM user_tab_columns 
                    WHERE table_name = UPPER('{self.table_name}')
                ) c
                GROUP BY c.column_name
                ORDER BY cardinality_percentage ASC
            """,
            'severity': 'MEDIUM'
        })
        
        return sqls

def main():
    st.set_page_config(
        page_title="Oracle Data Quality SQL Generator",
        page_icon="🔍",
        layout="wide"
    )
    
    st.title("🔍 Oracle Data Quality SQL Generator")
    st.markdown("Generate comprehensive data quality validation SQLs for Oracle databases")
    
    # Initialize session state
    if 'generator' not in st.session_state:
        st.session_state.generator = OracleDataQualityGenerator()
    
    # Sidebar for input
    with st.sidebar:
        st.header("📋 Configuration")
        
        # Schema input
        schema = st.text_input(
            "Schema Name",
            value=st.session_state.get('schema', ''),
            help="Enter the Oracle schema name (e.g., HR, SCOTT)"
        )
        
        # Table input
        table_name = st.text_input(
            "Table Name",
            value=st.session_state.get('table_name', ''),
            help="Enter the table name to analyze"
        )
        
        # Update generator
        if schema and table_name:
            st.session_state.generator.schema = schema.upper()
            st.session_state.generator.table_name = table_name.upper()
        
        st.markdown("---")
        st.markdown("### 📊 Data Quality Categories")
        st.markdown("- **Table Level**: Row counts, duplicates")
        st.markdown("- **Column Level**: Nulls, data types, lengths")
        st.markdown("- **Data Integrity**: Constraints, referential integrity")
        st.markdown("- **Anomaly Detection**: Outliers, unusual patterns")
        st.markdown("- **Statistical Analysis**: Distributions, cardinality")
    
    # Main content
    if schema and table_name:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.success(f"✅ Analyzing: **{schema.upper()}.{table_name.upper()}**")
        
        with col2:
            if st.button("🔄 Generate SQLs", type="primary"):
                with st.spinner("Generating data quality SQLs..."):
                    sqls = st.session_state.generator.generate_data_quality_sqls()
                    st.session_state.sqls = sqls
        
        # Display generated SQLs
        if 'sqls' in st.session_state:
            st.markdown("---")
            st.header("📝 Generated Data Quality SQLs")
            
            # Category tabs
            categories = list(set(sql['category'] for sql in st.session_state.sqls))
            tabs = st.tabs(categories)
            
            for i, category in enumerate(categories):
                with tabs[i]:
                    st.subheader(f"{category} Checks")
                    
                    category_sqls = [sql for sql in st.session_state.sqls if sql['category'] == category]
                    
                    for j, sql_obj in enumerate(category_sqls):
                        with st.expander(f"{sql_obj['check_name']} ({sql_obj['severity']})"):
                            st.markdown(f"**Description**: {sql_obj['description']}")
                            st.markdown(f"**Severity**: {sql_obj['severity']}")
                            
                            # SQL code block
                            st.code(sql_obj['sql'], language='sql')
                            
                            # Copy button
                            if st.button(f"📋 Copy SQL", key=f"copy_{i}_{j}"):
                                st.code(sql_obj['sql'], language='sql')
            
            # Download all SQLs
            st.markdown("---")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("📥 Download All SQLs"):
                    sql_text = ""
                    for sql_obj in st.session_state.sqls:
                        sql_text += f"-- {sql_obj['check_name']}\n"
                        sql_text += f"-- {sql_obj['description']}\n"
                        sql_text += f"-- Severity: {sql_obj['severity']}\n\n"
                        sql_text += sql_obj['sql'] + "\n\n" + "="*80 + "\n\n"
                    
                    st.download_button(
                        label="💾 Download SQL File",
                        data=sql_text,
                        file_name=f"data_quality_{schema}_{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql",
                        mime="text/plain"
                    )
            
            with col2:
                if st.button("📊 Export Metadata"):
                    metadata = {
                        'schema': schema,
                        'table_name': table_name,
                        'generated_at': datetime.now().isoformat(),
                        'total_checks': len(st.session_state.sqls),
                        'categories': categories
                    }
                    
                    st.download_button(
                        label="📋 Download Metadata",
                        data=json.dumps(metadata, indent=2),
                        file_name=f"metadata_{schema}_{table_name}.json",
                        mime="application/json"
                    )
            
            with col3:
                st.metric("Total Checks", len(st.session_state.sqls))
                st.metric("Categories", len(categories))
    
    else:
        st.info("👆 Please enter schema and table name in the sidebar to begin")
        
        # Show sample queries
        st.markdown("---")
        st.header("📚 Sample Oracle Metadata Queries")
        
        sample_queries = {
            "Table Information": """
                SELECT 
                    table_name,
                    num_rows,
                    blocks,
                    avg_row_len,
                    last_analyzed
                FROM user_tables 
                WHERE table_name = 'YOUR_TABLE_NAME'
            """,
            "Column Information": """
                SELECT 
                    column_name,
                    data_type,
                    data_length,
                    nullable,
                    data_default
                FROM user_tab_columns 
                WHERE table_name = 'YOUR_TABLE_NAME'
                ORDER BY column_id
            """,
            "Statistics Information": """
                SELECT 
                    column_name,
                    num_distinct,
                    num_nulls,
                    density,
                    last_analyzed
                FROM user_tab_col_statistics 
                WHERE table_name = 'YOUR_TABLE_NAME'
            """
        }
        
        for title, query in sample_queries.items():
            with st.expander(title):
                st.code(query, language='sql')

if __name__ == "__main__":
    main()
