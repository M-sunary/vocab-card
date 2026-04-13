@echo off
REM VocabFlow 后端快速启动脚本 (Windows)

echo ==========================================
echo   VocabFlow 后端启动脚本
echo ==========================================

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 激活虚拟环境...
call venv\Scripts\activate.bat

REM 安装依赖
echo 检查依赖...
pip install -r requirements.txt -q

REM 检查 .env 文件
if not exist ".env" (
    echo.
    echo 警告: 未找到 .env 配置文件
    echo 正在从 .env.example 创建...
    copy .env.example .env
    echo.
    echo 请编辑 .env 文件，填入正确的配置信息
    echo 然后重新运行此脚本
    pause
    exit /b 1
)

REM 启动服务
echo.
echo 启动后端服务...
echo API 文档: http://localhost:8000/docs
echo 按 Ctrl+C 停止服务
echo.

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

pause
