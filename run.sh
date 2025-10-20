#!/bin/bash
# 便捷运行脚本 - 自动激活虚拟环境并运行程序

# 检查虚拟环境是否存在
if [ ! -d "venv" ]; then
    echo "❌ 错误: 虚拟环境不存在"
    echo "请先运行: ./setup.sh"
    exit 1
fi

# 激活虚拟环境
source venv/bin/activate

# 检查 GITHUB_TOKEN
if [ -z "$GITHUB_TOKEN" ]; then
    echo "⚠️  警告: 未设置 GITHUB_TOKEN 环境变量"
    echo ""
    echo "建议设置 token 以避免 GitHub API 限制:"
    echo "  export GITHUB_TOKEN=your_token_here"
    echo ""
    echo "获取 token: https://github.com/settings/tokens"
    echo "需要权限: public_repo"
    echo ""
    read -p "是否继续？(y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "已取消"
        exit 1
    fi
    echo ""
fi

# 运行程序
echo "开始运行 CTF-Archives Dumper..."
echo ""
python dumper.py "$@"

# 保持虚拟环境激活状态，让用户手动 deactivate
echo ""
echo "程序运行完成！"
echo "虚拟环境仍处于激活状态"
echo "如需退出虚拟环境，请运行: deactivate"

