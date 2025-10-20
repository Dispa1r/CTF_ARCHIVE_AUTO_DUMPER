#!/bin/bash
# 自动设置脚本 - 创建虚拟环境并安装依赖

set -e

echo "======================================"
echo "  CTF-Archives Dumper 安装向导"
echo "======================================"
echo ""

# 检查 Python 3
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到 python3"
    echo "请先安装 Python 3: brew install python3"
    exit 1
fi

echo "✓ Python 3 已安装: $(python3 --version)"

# 检查 Git
if ! command -v git &> /dev/null; then
    echo "❌ 错误: 未找到 git"
    echo "请先安装 Git: brew install git"
    exit 1
fi

echo "✓ Git 已安装: $(git --version)"

# 创建虚拟环境
if [ -d "venv" ]; then
    echo ""
    echo "虚拟环境已存在，跳过创建..."
else
    echo ""
    echo "正在创建虚拟环境..."
    python3 -m venv venv
    echo "✓ 虚拟环境创建成功"
fi

# 激活虚拟环境
echo ""
echo "激活虚拟环境..."
source venv/bin/activate

# 升级 pip
echo ""
echo "升级 pip..."
pip install --upgrade pip -q

# 安装依赖
echo ""
echo "安装依赖..."
pip install -r requirements.txt -q

echo ""
echo "======================================"
echo "  ✅ 安装完成！"
echo "======================================"
echo ""
echo "使用方法："
echo ""
echo "1. 激活虚拟环境："
echo "   source venv/bin/activate"
echo ""
echo "2. 运行程序："
echo "   python dumper.py"
echo ""
echo "3. 或者使用便捷脚本（会自动激活虚拟环境）："
echo "   ./run.sh"
echo ""
echo "4. 退出虚拟环境："
echo "   deactivate"
echo ""
echo "提示: 建议设置 GITHUB_TOKEN 以避免 API 限制"
echo "      export GITHUB_TOKEN=your_token_here"
echo ""

