# Auto CTF Dumper
[generated mainly by cursor]

todo: add auto analyze agent
一个自动化工具，用于 dump [CTF-Archives](https://github.com/CTF-Archives) 组织下的所有仓库及其最新的 release。

## 功能特性

- 🔍 自动获取 CTF-Archives 组织的所有仓库
- 🎯 **智能过滤** - 只克隆有 release 的仓库（节省空间和时间）
- ⏰ **按时间排序** - 优先处理最新更新的仓库
- 📦 批量克隆/更新所有仓库
- 🎯 自动下载每个仓库的最新 release 及其附件
- 📂 **自动解压下载的压缩包**（支持 zip, tar.gz, tar.bz2, tar.xz, rar, 7z 等格式）
- 🗑️ **自动清理** - 解压后删除原压缩包（节省磁盘空间）
- ⚙️ **灵活配置** - 支持手动跳过指定仓库或通过配置文件管理
- 🎯 **精准过滤** - 可选择只下载 README 中包含特定关键字（如 "pwn"）的仓库
- 📊 生成详细的统计报告
- 💾 保存 release 元信息
- 🔄 支持增量更新（已存在的仓库会自动拉取更新）

## 环境要求

- Python 3.6+
- Git
- 网络连接

## 安装

### 方式 1: 一键安装（推荐）

```bash
# 1. 进入项目目录
cd auto-ctf-dumper

# 2. 运行安装脚本
./setup.sh
```

安装脚本会自动创建虚拟环境并安装所有依赖。

### 方式 2: 手动安装

```bash
# 1. 进入项目目录
cd auto-ctf-dumper

# 2. 创建虚拟环境
python3 -m venv venv

# 3. 激活虚拟环境
source venv/bin/activate  # macOS/Linux
# 或 venv\Scripts\activate  # Windows

# 4. 安装依赖
pip install -r requirements.txt
```

**注意**: macOS 用户必须使用虚拟环境（由于系统 Python 环境限制）

## 使用方法

### 基本使用

**使用便捷脚本（推荐）：**
```bash
# 下载所有仓库和 release
./run.sh
```

**或手动运行：**
```bash
# 先激活虚拟环境
source venv/bin/activate

# 运行程序
python dumper.py
```

### 使用 GitHub Token（推荐）

为了避免 GitHub API 的速率限制，强烈建议使用 Personal Access Token：

```bash
# 方法 1: 通过环境变量（推荐）
export GITHUB_TOKEN=YOUR_GITHUB_TOKEN
./run.sh

# 方法 2: 通过命令行参数
./run.sh --token YOUR_GITHUB_TOKEN
```

**如何获取 GitHub Token：**
1. 访问 https://github.com/settings/tokens
2. 点击 "Generate new token (classic)"
3. 选择 `public_repo` 权限（用于访问公开仓库）
4. 生成并保存 token

### 高级选项

```bash
# 只克隆仓库，不下载 release
./run.sh --no-releases

# 只下载 release，不克隆仓库
./run.sh --no-clone

# 指定输出目录
./run.sh --output /path/to/custom/output

# 跳过指定的仓库（手动配置）
./run.sh --skip-repos repo1 repo2 repo3

# 只下载 README 中包含 pwn 关键字的仓库
./run.sh --only-pwn

# 使用配置文件
./run.sh --config config.json

# 完整示例
./run.sh --token YOUR_TOKEN --output ~/ctf-archive-backup --only-pwn --skip-repos test-repo
```

### 配置文件

你可以创建一个 JSON 配置文件来管理跳过的仓库列表：

```json
{
  "skip_repos": [
    "repo-name-1",
    "repo-name-2",
    "repo-name-3"
  ],
  "only_pwn_repos": true
}
```

使用配置文件：
```bash
./run.sh --config config.json
```

配置文件说明：
- `skip_repos`: 要跳过的仓库名称列表
- `only_pwn_repos`: 是否只下载 README 中包含 "pwn" 关键字的仓库（跳过没有 pwn 字眼的）

命令行参数会与配置文件合并，命令行参数优先级更高。

### 查看帮助

```bash
# 激活虚拟环境后
source venv/bin/activate
python dumper.py --help
```

## 输出结构

```
output/
├── repositories/           # 只包含有 release 的仓库
│   ├── repo1/             # 有 release 的仓库
│   │   ├── .git/          # Git 仓库数据
│   │   ├── README.md      # 仓库文件
│   │   ├── ...            # 其他仓库文件
│   │   └── releases/      # 该仓库的 release（在仓库目录内）
│   │       └── v1.0.0/
│   │           ├── release_info.json    # release 元信息
│   │           ├── attachment1/         # 解压后的文件
│   │           └── attachment2/         # 解压后的文件
│   │                                    # 注意：原压缩包已删除
│   └── repo2/             # 另一个有 release 的仓库
│       ├── .git/
│       ├── ...
│       └── releases/
│           └── v2.0.0/
│               └── ...
└── stats.json            # 统计信息（包含跳过的仓库列表）
```

## 统计信息

运行完成后，会在输出目录生成 `stats.json` 文件，包含以下信息：

- 总仓库数
- 成功克隆/更新的仓库数
- 有 release 的仓库数
- 成功下载的 release 数
- 失败的仓库列表
- 运行时间等

## 自动解压功能

程序会自动解压下载的压缩包附件：

### 支持的格式
- ✅ **ZIP** (.zip) - 使用 Python 内置 zipfile
- ✅ **TAR.GZ** (.tar.gz, .tgz) - 使用 Python 内置 tarfile
- ✅ **TAR.BZ2** (.tar.bz2, .tbz2, .tbz) - 使用 Python 内置 tarfile
- ✅ **TAR.XZ** (.tar.xz, .txz) - 使用 Python 内置 tarfile
- ✅ **TAR** (.tar) - 使用 Python 内置 tarfile
- ⚠️ **RAR** (.rar) - 需要安装 `unrar` 工具
- ⚠️ **7Z** (.7z) - 需要安装 `p7zip` 工具

### 安装额外工具（可选）

```bash
# macOS
brew install unrar p7zip

# Ubuntu/Debian
sudo apt-get install unrar p7zip-full

# CentOS/RHEL
sudo yum install unrar p7zip
```

### 解压行为

- 压缩包会解压到同名目录（去除扩展名）
- 例如：`challenge.zip` → `challenge/` 目录
- **解压成功后自动删除原压缩包**（节省磁盘空间）
- 如果解压目录已存在，会跳过解压

## 重要特性

### 🎯 智能过滤
**只克隆有 release 的仓库** - 程序会先检查仓库是否有 release，没有 release 的仓库会自动跳过，不占用磁盘空间。

### ⏰ 时间排序
**优先处理最新仓库** - 按照仓库更新时间倒序处理，确保最新的题目优先下载。

### 🗑️ 自动清理
**解压后删除压缩包** - 解压成功后自动删除原压缩包，节省约 50% 的磁盘空间。

## 注意事项

1. **磁盘空间**：
   - 只下载有 release 的仓库（约 25-30 个）
   - 解压后自动删除压缩包，节省空间
   - 建议至少 **30-50 GB** 磁盘空间
2. **网络稳定**：建议在稳定的网络环境下运行
3. **API 限制**：
   - 不使用 token：每小时 60 次请求
   - 使用 token：每小时 5000 次请求
4. **增量更新**：重复运行脚本会自动更新已存在的仓库，跳过已下载的文件

## 示例输出

```
[*] 开始时间: 2025-10-20 10:00:00
[*] 输出目录: /Users/xxx/auto-ctf-dumper/output
[*] 正在获取 CTF-Archives 组织的所有仓库...
[+] 已获取 100 个仓库...
[+] 共找到 115 个仓库

============================================================
[*] 进度: 1/115
[*] 处理仓库: 2025-SDNISC-haixuan
[*] 正在克隆仓库...
[+] 仓库克隆成功: 2025-SDNISC-haixuan
[-] 仓库 2025-SDNISC-haixuan 没有 release

============================================================
[*] 进度: 2/115
[*] 处理仓库: ctf-docker-template
[*] 仓库已存在，正在更新...
[+] 仓库更新成功: ctf-docker-template
[+] 找到最新 release: v2.1.0
[*] 下载 release v2.1.0 的 2 个附件...
[*] 下载: template.zip (1.23 MB)
[+] 下载完成: template.zip

...

============================================================
[*] 完成!
[*] 总耗时: 0:15:32
[*] 总仓库数: 115
[*] 成功克隆/更新: 115
[*] 有 release 的仓库: 28
[*] 成功下载 release: 28
[*] 统计信息已保存到: output/stats.json
```

## 常见问题

### Q: API 速率限制怎么办？
A: 使用 GitHub Personal Access Token 可以将限制从 60/小时提升到 5000/小时。

### Q: 如何跳过某些不需要的仓库？
A: 有两种方式：
1. 使用命令行参数：`./run.sh --skip-repos repo1 repo2`
2. 创建配置文件：`./run.sh --config config.json`

### Q: 如何只下载 pwn 类题目的 release？
A: 使用 `--only-pwn` 参数，程序会检查 README 中是否包含 "pwn" 关键字，如果不包含则跳过下载 release：
```bash
./run.sh --only-pwn
```

### Q: 下载中断了怎么办？
A: 直接重新运行脚本即可，已下载的内容会自动跳过。

### Q: 如何下载所有历史 release 而不是只下载最新的？
A: 目前只支持下载最新 release，如需下载所有历史版本，需要修改代码。

## License

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

