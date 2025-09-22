@echo off
echo Running Streamlit diagnostic...
python diagnose.py
echo.
echo If diagnostic passed, trying to run Streamlit...
streamlit run test_streamlit.py
pause
