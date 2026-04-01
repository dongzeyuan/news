@echo off
chcp 65001 >nul  # 设置控制台为 UTF-8 编码，避免中文乱码
cd /d %~dp0      # 切换到脚本所在目录（即项目根目录）
echo 正在激活虚拟环境并抓取最新新闻...
call venv\Scripts\activate
python scripts/run_fetcher.py
if errorlevel 1 (
    echo 抓取失败，请检查错误信息。
    pause
    exit /b %errorlevel%
)
echo.
echo 抓取完成！启动 Web 服务器（请勿关闭此窗口）...
echo 按 Ctrl+C 可停止 Web 服务器。
python web\app.py
pause
