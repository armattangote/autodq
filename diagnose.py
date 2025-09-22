#!/usr/bin/env python3
"""
Diagnostic script to identify Streamlit issues
"""

import sys
import subprocess

def check_python_version():
    print(f"Python version: {sys.version}")
    print(f"Python executable: {sys.executable}")

def check_imports():
    print("\nChecking imports...")
    try:
        import streamlit
        print(f"✅ Streamlit version: {streamlit.__version__}")
    except ImportError as e:
        print(f"❌ Streamlit import error: {e}")
        return False
    
    try:
        import pandas
        print(f"✅ Pandas version: {pandas.__version__}")
    except ImportError as e:
        print(f"❌ Pandas import error: {e}")
        return False
    
    try:
        import numpy
        print(f"✅ Numpy version: {numpy.__version__}")
    except ImportError as e:
        print(f"❌ Numpy import error: {e}")
        return False
    
    return True

def check_streamlit_command():
    print("\nChecking Streamlit command...")
    try:
        result = subprocess.run([sys.executable, "-m", "streamlit", "--version"], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ Streamlit command works: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ Streamlit command failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error running Streamlit command: {e}")
        return False

def main():
    print("🔍 Streamlit Diagnostic Tool")
    print("=" * 40)
    
    check_python_version()
    
    if not check_imports():
        print("\n💡 Solution: Install missing packages with:")
        print("   pip install streamlit pandas numpy")
        return
    
    if not check_streamlit_command():
        print("\n💡 Solution: Try reinstalling Streamlit:")
        print("   pip uninstall streamlit")
        print("   pip install streamlit")
        return
    
    print("\n✅ All checks passed! Streamlit should work.")
    print("\n🚀 Try running:")
    print("   streamlit run test_streamlit.py")

if __name__ == "__main__":
    main()
