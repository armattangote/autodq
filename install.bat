@echo off
echo Installing Oracle Data Quality SQL Generator dependencies...
pip install streamlit>=1.28.0
pip install pandas>=2.0.0
pip install numpy>=1.24.0
echo.
echo Installation complete! 
echo.
echo To run the application, use:
echo   streamlit run autodq.py
echo.
pause
