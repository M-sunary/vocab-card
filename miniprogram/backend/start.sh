#!/bin/bash
# VocabFlow 后端快速启动脚本

echo "=========================================="
echo "  VocabFlow 后端启动脚本"
echo "=========================================="

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3，请先安装 Python"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "检查依赖..."
pip install -r requirements.txt -q

# 检查 .env 文件
if [ ! -f ".env" ]; then
    echo ""
    echo "警告: 未找到 .env 配置文件"
    echo "正在从 .env.example 创建..."
    cp .env.example .env
    echo ""
    echo "请编辑 .env 文件，填入正确的配置信息"
    echo "然后重新运行此脚本"
    exit 1
fi

# 启动服务
echo ""
echo "启动后端服务..."
echo "API 文档: http://localhost:8000/docs"
echo "按 Ctrl+C 停止服务"
echo ""

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
