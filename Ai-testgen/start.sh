#!/bin/bash

# AI TestGen 启动脚本
# 简化服务启动过程，支持不同环境配置

set -e

echo "🚀 AI TestGen 启动脚本"
echo "========================"

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: Python 3 未安装"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "⚠️  未找到虚拟环境，正在创建..."
    python3 -m venv venv
    echo "✅ 虚拟环境创建成功"
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 升级pip
echo "📦 升级pip..."
pip install --upgrade pip

# 安装依赖
echo "📥 安装依赖..."
pip install -r requirements.txt

# 检查环境变量文件
if [ ! -f ".env" ]; then
    echo "⚠️  未找到 .env 文件，正在创建..."
    cp .env.example .env
    echo "✅ .env 文件创建成功，请编辑此文件配置你的API密钥"
    echo ""
    echo "📝 配置提示:"
    echo "  - QWEN_API_KEY: 通义千问API密钥"
    echo "  - QIANFAN_API_KEY: 百度千帆API密钥"
    echo "  - DOBAO_API_KEY: 豆包大模型API密钥"
    echo ""
    echo "按任意键继续启动，或按 Ctrl+C 退出配置..."
    read -n 1 -s
    echo ""
fi

# 启动应用
echo "🚀 启动应用..."
echo ""
echo "服务将在 http://localhost:8000 启动"
echo "API文档: http://localhost:8000/docs"
echo ""

python -m ai_testgen.api.main
