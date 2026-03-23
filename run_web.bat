@echo off
chcp 65001 >nul
cd /d %~dp0
echo 正在激活虚拟环境并启动 Web 服务器...
call venv\Scripts\activate
echo Web 服务器运行中，请访问 http://localhost:5000
echo 按 Ctrl+C 可停止服务器。
python web\app.py
pause