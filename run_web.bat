echo on
chcp 65001 >nul
cd /d %~dp0
echo Activating virtual environment and starting Web server...
call venv\Scripts\activate
echo Web server is running. Access at http://localhost:5000
echo Press Ctrl+C to stop the server.
python web\app.py 2>nul
pause