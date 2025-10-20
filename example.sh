#!/bin/bash
# CTF-Archives Dumper 使用示例

# 1. 安装依赖
echo "==> 安装依赖..."
pip3 install -r requirements.txt

# 2. 运行 dumper（建议先设置 GitHub Token）
echo ""
echo "==> 开始下载 CTF-Archives..."
echo "提示: 如果有 GitHub Token，建议使用以下方式运行："
echo "  export GITHUB_TOKEN=your_token_here"
echo "  python3 dumper.py"
echo ""
echo "或者直接："
echo "  python3 dumper.py --token your_token_here"
echo ""

# 检查是否设置了 GITHUB_TOKEN
if [ -z "$GITHUB_TOKEN" ]; then
    echo "警告: 未检测到 GITHUB_TOKEN 环境变量"
    echo "      GitHub API 限制: 每小时 60 次请求"
    echo "      建议设置 token 以获得每小时 5000 次请求的限制"
    echo ""
    read -p "是否继续？(y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "已取消"
        exit 1
    fi
fi

# 运行 dumper
python3 dumper.py "$@"

