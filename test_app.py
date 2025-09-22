#!/usr/bin/env python3
"""
Test script for Oracle Data Quality SQL Generator
"""

def test_imports():
    """Test if all required modules can be imported"""
    try:
        import streamlit as st
        print("✅ Streamlit imported successfully")
    except ImportError as e:
        print(f"❌ Streamlit import failed: {e}")
        return False
    
    try:
        import pandas as pd
        print("✅ Pandas imported successfully")
    except ImportError as e:
        print(f"❌ Pandas import failed: {e}")
        return False
    
    try:
        import json
        print("✅ JSON imported successfully")
    except ImportError as e:
        print(f"❌ JSON import failed: {e}")
        return False
    
    try:
        from datetime import datetime
        print("✅ Datetime imported successfully")
    except ImportError as e:
        print(f"❌ Datetime import failed: {e}")
        return False
    
    return True

def test_generator_class():
    """Test the OracleDataQualityGenerator class"""
    try:
        from autodq import OracleDataQualityGenerator
        generator = OracleDataQualityGenerator()
        generator.schema = "HR"
        generator.table_name = "EMPLOYEES"
        
        # Test metadata queries
        queries = generator.get_metadata_queries()
        print(f"✅ Generated {len(queries)} metadata queries")
        
        # Test SQL generation
        sqls = generator.generate_data_quality_sqls()
        print(f"✅ Generated {len(sqls)} data quality SQLs")
        
        return True
    except Exception as e:
        print(f"❌ Generator class test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🔍 Testing Oracle Data Quality SQL Generator")
    print("=" * 50)
    
    # Test imports
    print("\n📦 Testing imports...")
    imports_ok = test_imports()
    
    # Test generator class
    print("\n🏗️ Testing generator class...")
    generator_ok = test_generator_class()
    
    # Summary
    print("\n📊 Test Summary:")
    print("=" * 20)
    if imports_ok and generator_ok:
        print("✅ All tests passed! The application is ready to run.")
        print("\n🚀 To start the application, run:")
        print("   streamlit run autodq.py")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        if not imports_ok:
            print("💡 Install missing dependencies with: pip install -r requirements.txt")

if __name__ == "__main__":
    main()
