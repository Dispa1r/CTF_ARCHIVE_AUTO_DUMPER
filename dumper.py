#!/usr/bin/env python3
"""
CTF-Archives 自动 Dumper
自动获取 CTF-Archives 组织下的所有仓库并下载最新的 release
"""

import os
import sys
import json
import requests
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
import argparse
from datetime import datetime
import time
import zipfile
import tarfile
import shutil
import base64


class CTFArchivesDumper:
    """CTF-Archives 仓库和 release 下载器"""
    
    def __init__(self, token: Optional[str] = None, output_dir: str = "output", skip_repos: Optional[List[str]] = None, only_pwn_repos: bool = False):
        """
        初始化 Dumper
        
        Args:
            token: GitHub Personal Access Token (可选，但建议提供以避免 API 限制)
            output_dir: 输出目录
            skip_repos: 要跳过的仓库名称列表
            only_pwn_repos: 是否只下载 README 中包含 pwn 关键字的仓库（跳过没有 pwn 字眼的）
        """
        self.org_name = "CTF-Archives"
        self.token = token
        self.output_dir = Path(output_dir)
        self.repos_dir = self.output_dir / "repositories"
        self.base_url = "https://api.github.com"
        self.skip_repos = set(skip_repos) if skip_repos else set()
        self.only_pwn_repos = only_pwn_repos
        
        # 创建目录
        self.repos_dir.mkdir(parents=True, exist_ok=True)
        
        # 设置请求头
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
        
        # 打印配置信息
        if self.skip_repos:
            print(f"[*] 配置了跳过的仓库: {', '.join(self.skip_repos)}")
        if self.only_pwn_repos:
            print(f"[*] 只下载 README 中包含 'pwn' 关键字的仓库")
    
    def get_all_repositories(self) -> List[Dict]:
        """获取组织下的所有仓库"""
        print(f"[*] 正在获取 {self.org_name} 组织的所有仓库...")
        
        repos = []
        page = 1
        per_page = 100
        
        while True:
            url = f"{self.base_url}/orgs/{self.org_name}/repos"
            params = {
                "per_page": per_page,
                "page": page,
                "type": "all"
            }
            
            try:
                response = requests.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                
                data = response.json()
                if not data:
                    break
                
                repos.extend(data)
                print(f"[+] 已获取 {len(repos)} 个仓库...")
                
                # 检查是否还有更多页面
                if len(data) < per_page:
                    break
                
                page += 1
                time.sleep(0.5)  # 避免触发 API 限制
                
            except requests.exceptions.RequestException as e:
                print(f"[!] 获取仓库列表失败: {e}")
                if hasattr(e.response, 'json'):
                    print(f"[!] 错误详情: {e.response.json()}")
                sys.exit(1)
        
        print(f"[+] 共找到 {len(repos)} 个仓库")
        return repos
    
    def clone_repository(self, repo: Dict) -> bool:
        """
        克隆仓库
        
        Args:
            repo: 仓库信息字典
            
        Returns:
            是否成功克隆
        """
        repo_name = repo["name"]
        clone_url = repo["clone_url"]
        repo_path = self.repos_dir / repo_name
        
        print(f"\n[*] 处理仓库: {repo_name}")
        
        # 如果仓库已存在，尝试更新
        if repo_path.exists():
            print(f"[*] 仓库已存在，正在更新...")
            try:
                subprocess.run(
                    ["git", "-C", str(repo_path), "pull"],
                    check=True,
                    capture_output=True,
                    text=True
                )
                print(f"[+] 仓库更新成功: {repo_name}")
                return True
            except subprocess.CalledProcessError as e:
                print(f"[!] 仓库更新失败: {e.stderr}")
                return False
        else:
            # 克隆新仓库
            print(f"[*] 正在克隆仓库...")
            try:
                subprocess.run(
                    ["git", "clone", clone_url, str(repo_path)],
                    check=True,
                    capture_output=True,
                    text=True
                )
                print(f"[+] 仓库克隆成功: {repo_name}")
                return True
            except subprocess.CalledProcessError as e:
                print(f"[!] 仓库克隆失败: {e.stderr}")
                return False
    
    def check_readme_for_pwn(self, repo_name: str) -> bool:
        """
        检查仓库的 README.md 是否包含 pwn 关键字
        
        Args:
            repo_name: 仓库名称
            
        Returns:
            如果 README 包含 pwn 关键字返回 True，否则返回 False
        """
        repo_path = self.repos_dir / repo_name
        readme_path = repo_path / "README.md"
        
        # 如果本地已有 README，直接读取
        if readme_path.exists():
            try:
                with open(readme_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read().lower()
                    return 'pwn' in content or 'Pwn' in content or 'PWN' in content
            except Exception as e:
                print(f"[!] 读取本地 README 失败: {e}")
        
        # 如果本地没有，从 GitHub API 获取
        url = f"{self.base_url}/repos/{self.org_name}/{repo_name}/readme"
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 404:
                # 没有 README
                return False
            
            response.raise_for_status()
            readme_data = response.json()
            
            # GitHub API 返回的是 base64 编码的内容
            content = base64.b64decode(readme_data.get('content', '')).decode('utf-8', errors='ignore').lower()
            return 'pwn' in content
            
        except requests.exceptions.RequestException as e:
            print(f"[!] 获取 README 失败: {e}")
            return False
        except Exception as e:
            print(f"[!] 处理 README 内容失败: {e}")
            return False
    
    def get_latest_release(self, repo: Dict) -> Optional[Dict]:
        """
        获取仓库的最新 release
        
        Args:
            repo: 仓库信息字典
            
        Returns:
            最新 release 的信息，如果没有则返回 None
        """
        repo_name = repo["name"]
        url = f"{self.base_url}/repos/{self.org_name}/{repo_name}/releases/latest"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 404:
                print(f"[-] 仓库 {repo_name} 没有 release")
                return None
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"[!] 获取 release 信息失败: {e}")
            return None
    
    def extract_archive(self, file_path: Path) -> bool:
        """
        解压压缩包
        
        Args:
            file_path: 压缩包文件路径
            
        Returns:
            是否成功解压
        """
        file_name = file_path.name
        extract_dir = file_path.parent / file_path.stem
        
        # 检查文件类型
        if file_name.endswith('.zip'):
            print(f"[*] 解压 ZIP: {file_name}")
            try:
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except Exception as e:
                print(f"[!] 解压失败: {file_name} - {e}")
                return False
                
        elif file_name.endswith(('.tar.gz', '.tgz')):
            print(f"[*] 解压 TAR.GZ: {file_name}")
            try:
                with tarfile.open(file_path, 'r:gz') as tar_ref:
                    tar_ref.extractall(extract_dir)
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except Exception as e:
                print(f"[!] 解压失败: {file_name} - {e}")
                return False
                
        elif file_name.endswith(('.tar.bz2', '.tbz2', '.tbz')):
            print(f"[*] 解压 TAR.BZ2: {file_name}")
            try:
                with tarfile.open(file_path, 'r:bz2') as tar_ref:
                    tar_ref.extractall(extract_dir)
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except Exception as e:
                print(f"[!] 解压失败: {file_name} - {e}")
                return False
                
        elif file_name.endswith(('.tar.xz', '.txz')):
            print(f"[*] 解压 TAR.XZ: {file_name}")
            try:
                with tarfile.open(file_path, 'r:xz') as tar_ref:
                    tar_ref.extractall(extract_dir)
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except Exception as e:
                print(f"[!] 解压失败: {file_name} - {e}")
                return False
                
        elif file_name.endswith('.tar'):
            print(f"[*] 解压 TAR: {file_name}")
            try:
                with tarfile.open(file_path, 'r') as tar_ref:
                    tar_ref.extractall(extract_dir)
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except Exception as e:
                print(f"[!] 解压失败: {file_name} - {e}")
                return False
                
        elif file_name.endswith('.rar'):
            print(f"[*] 解压 RAR: {file_name}")
            print(f"[!] RAR 格式需要安装 unrar 工具")
            try:
                # 尝试使用 unrar 命令
                subprocess.run(
                    ["unrar", "x", "-o+", str(file_path), str(extract_dir)],
                    check=True,
                    capture_output=True,
                    text=True
                )
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except FileNotFoundError:
                print(f"[!] 未找到 unrar 命令，请安装: brew install unrar")
                return False
            except subprocess.CalledProcessError as e:
                print(f"[!] 解压失败: {file_name} - {e.stderr}")
                return False
                
        elif file_name.endswith('.7z'):
            print(f"[*] 解压 7Z: {file_name}")
            print(f"[!] 7Z 格式需要安装 7z 工具")
            try:
                # 尝试使用 7z 命令
                subprocess.run(
                    ["7z", "x", f"-o{extract_dir}", str(file_path)],
                    check=True,
                    capture_output=True,
                    text=True
                )
                print(f"[+] 解压完成: {file_name} -> {extract_dir.name}/")
                # 删除原压缩包
                file_path.unlink()
                print(f"[+] 已删除原文件: {file_name}")
                return True
            except FileNotFoundError:
                print(f"[!] 未找到 7z 命令，请安装: brew install p7zip")
                return False
            except subprocess.CalledProcessError as e:
                print(f"[!] 解压失败: {file_name} - {e.stderr}")
                return False
        
        # 不是压缩包，不处理
        return False
    
    def download_release_assets(self, repo: Dict, release: Dict) -> bool:
        """
        下载 release 的所有资源文件
        
        Args:
            repo: 仓库信息字典
            release: release 信息字典
            
        Returns:
            是否成功下载
        """
        repo_name = repo["name"]
        release_tag = release["tag_name"]
        assets = release.get("assets", [])
        
        if not assets:
            print(f"[-] Release {release_tag} 没有附件")
            # 即使没有附件，也保存 release 信息
            self.save_release_info(repo_name, release)
            return True
        
        # 在仓库目录内创建 releases 目录
        repo_path = self.repos_dir / repo_name
        release_dir = repo_path / "releases" / release_tag
        release_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"[*] 下载 release {release_tag} 的 {len(assets)} 个附件...")
        
        success = True
        for asset in assets:
            asset_name = asset["name"]
            download_url = asset["browser_download_url"]
            asset_path = release_dir / asset_name
            
            # 如果文件已存在，检查是否已解压
            if asset_path.exists():
                print(f"[*] 文件已存在，跳过下载: {asset_name}")
                # 检查是否已解压（解压目录是否存在）
                extract_dir = asset_path.parent / asset_path.stem
                if not extract_dir.exists():
                    # 文件存在但未解压，尝试解压
                    self.extract_archive(asset_path)
                continue
            
            print(f"[*] 下载: {asset_name} ({asset['size'] / 1024 / 1024:.2f} MB)")
            
            try:
                response = requests.get(download_url, stream=True, headers=self.headers)
                response.raise_for_status()
                
                with open(asset_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                
                print(f"[+] 下载完成: {asset_name}")
                
                # 尝试解压
                self.extract_archive(asset_path)
                
            except requests.exceptions.RequestException as e:
                print(f"[!] 下载失败: {asset_name} - {e}")
                success = False
        
        # 保存 release 信息
        self.save_release_info(repo_name, release)
        
        return success
    
    def save_release_info(self, repo_name: str, release: Dict):
        """保存 release 信息到 JSON 文件"""
        repo_path = self.repos_dir / repo_name
        release_dir = repo_path / "releases" / release["tag_name"]
        release_dir.mkdir(parents=True, exist_ok=True)
        
        info_file = release_dir / "release_info.json"
        with open(info_file, 'w', encoding='utf-8') as f:
            json.dump(release, f, indent=2, ensure_ascii=False)
    
    def run(self, clone_repos: bool = True, download_releases: bool = True):
        """
        运行 dumper
        
        Args:
            clone_repos: 是否克隆仓库
            download_releases: 是否下载 release
        """
        start_time = datetime.now()
        print(f"[*] 开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"[*] 输出目录: {self.output_dir.absolute()}")
        
        # 获取所有仓库
        repos = self.get_all_repositories()
        
        if not repos:
            print("[!] 没有找到任何仓库")
            return
        
        # 按照更新时间排序（降序，最新的在前面）
        print(f"[*] 按照更新时间排序...")
        repos.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
        print(f"[+] 最新的仓库: {repos[0]['name']} (更新于 {repos[0].get('updated_at', 'N/A')})")
        
        # 统计信息
        stats = {
            "total_repos": len(repos),
            "repos_checked": 0,
            "repos_with_releases": 0,
            "repos_without_releases": 0,
            "cloned_repos": 0,
            "downloaded_releases": 0,
            "failed_repos": [],
            "skipped_repos": [],  # 没有 release 的仓库
            "skipped_by_config": [],  # 配置跳过的仓库
            "skipped_by_pwn": []  # 因为 README 包含 pwn 而跳过的仓库
        }
        
        # 处理每个仓库
        for i, repo in enumerate(repos, 1):
            print(f"\n{'='*60}")
            print(f"[*] 进度: {i}/{len(repos)}")
            
            repo_name = repo["name"]
            repo_updated = repo.get('updated_at', 'N/A')
            print(f"[*] 仓库: {repo_name} (更新于 {repo_updated})")
            
            stats["repos_checked"] += 1
            
            # 检查是否在跳过列表中
            if repo_name in self.skip_repos:
                print(f"[-] 仓库在跳过列表中，跳过处理")
                stats["skipped_by_config"].append(repo_name)
                continue
            
            # 先检查是否有 release
            release = None
            if download_releases or clone_repos:
                print(f"[*] 检查 release...")
                release = self.get_latest_release(repo)
                
                if release:
                    stats["repos_with_releases"] += 1
                    print(f"[+] 找到最新 release: {release['tag_name']}")
                else:
                    stats["repos_without_releases"] += 1
                    print(f"[-] 没有 release，跳过此仓库")
                    stats["skipped_repos"].append(repo_name)
                    continue  # 没有 release，跳过克隆
            
            # 克隆仓库（只克隆有 release 的）
            if clone_repos and release:
                if self.clone_repository(repo):
                    stats["cloned_repos"] += 1
                else:
                    stats["failed_repos"].append(repo_name)
            
            # 检查 README 是否包含 pwn（如果启用了此选项）
            skip_download = False
            if download_releases and release and self.only_pwn_repos:
                print(f"[*] 检查 README 是否包含 pwn 关键字...")
                has_pwn = self.check_readme_for_pwn(repo_name)
                if not has_pwn:
                    print(f"[-] README 不包含 pwn 关键字，跳过下载 release")
                    stats["skipped_by_pwn"].append(repo_name)
                    skip_download = True
                else:
                    print(f"[+] README 包含 pwn 关键字，继续下载")
            
            # 下载 release（如果没有被 pwn 检查跳过）
            if download_releases and release and not skip_download:
                if self.download_release_assets(repo, release):
                    stats["downloaded_releases"] += 1
            
            # 避免触发 API 限制
            time.sleep(0.5)
        
        # 打印统计信息
        end_time = datetime.now()
        duration = end_time - start_time
        
        print(f"\n{'='*60}")
        print("[*] 完成!")
        print(f"[*] 总耗时: {duration}")
        print(f"[*] 总仓库数: {stats['total_repos']}")
        print(f"[*] 有 release 的仓库: {stats['repos_with_releases']}")
        print(f"[*] 没有 release 的仓库: {stats['repos_without_releases']} (已跳过)")
        print(f"[*] 成功克隆/更新: {stats['cloned_repos']}")
        print(f"[*] 成功下载 release: {stats['downloaded_releases']}")
        
        if stats["failed_repos"]:
            print(f"[!] 失败的仓库: {', '.join(stats['failed_repos'])}")
        
        if stats["skipped_by_config"]:
            print(f"[*] 配置跳过的仓库: {len(stats['skipped_by_config'])} 个")
            if len(stats["skipped_by_config"]) <= 10:
                print(f"    {', '.join(stats['skipped_by_config'])}")
            else:
                print(f"    前 10 个: {', '.join(stats['skipped_by_config'][:10])}...")
        
        if stats["skipped_by_pwn"]:
            print(f"[*] 因不包含 pwn 关键字跳过的仓库: {len(stats['skipped_by_pwn'])} 个")
            if len(stats["skipped_by_pwn"]) <= 10:
                print(f"    {', '.join(stats['skipped_by_pwn'])}")
            else:
                print(f"    前 10 个: {', '.join(stats['skipped_by_pwn'][:10])}...")
        
        if stats["skipped_repos"]:
            print(f"[*] 跳过的仓库（无 release）: {len(stats['skipped_repos'])} 个")
            if len(stats["skipped_repos"]) <= 10:
                print(f"    {', '.join(stats['skipped_repos'])}")
            else:
                print(f"    前 10 个: {', '.join(stats['skipped_repos'][:10])}...")

        
        # 保存统计信息
        stats_file = self.output_dir / "stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump({
                **stats,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration_seconds": duration.total_seconds()
            }, f, indent=2, ensure_ascii=False)
        
        print(f"[*] 统计信息已保存到: {stats_file}")


def load_config_file(config_path: str) -> Dict:
    """从配置文件加载配置"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"[!] 配置文件不存在: {config_path}")
        return {}
    except json.JSONDecodeError as e:
        print(f"[!] 配置文件格式错误: {e}")
        return {}


def main():
    parser = argparse.ArgumentParser(
        description='CTF-Archives 仓库和 release 自动下载工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用默认设置（下载所有仓库和 release）
  python dumper.py
  
  # 使用 GitHub Token（推荐，避免 API 限制）
  python dumper.py --token YOUR_GITHUB_TOKEN
  
  # 只克隆仓库，不下载 release
  python dumper.py --no-releases
  
  # 只下载 release，不克隆仓库
  python dumper.py --no-clone
  
  # 指定输出目录
  python dumper.py --output /path/to/output
  
  # 跳过指定的仓库
  python dumper.py --skip-repos repo1 repo2 repo3
  
  # 只下载 README 中包含 pwn 的仓库
  python dumper.py --only-pwn
  
  # 使用配置文件
  python dumper.py --config config.json
        """
    )
    
    parser.add_argument(
        '--token',
        help='GitHub Personal Access Token（推荐使用以避免 API 限制）',
        default=os.environ.get('GITHUB_TOKEN')
    )
    
    parser.add_argument(
        '--output',
        help='输出目录（默认: output）',
        default='output'
    )
    
    parser.add_argument(
        '--no-clone',
        action='store_true',
        help='不克隆仓库'
    )
    
    parser.add_argument(
        '--no-releases',
        action='store_true',
        help='不下载 release'
    )
    
    parser.add_argument(
        '--skip-repos',
        nargs='+',
        help='要跳过的仓库名称列表',
        default=[]
    )
    
    parser.add_argument(
        '--only-pwn',
        action='store_true',
        help='只下载 README 中包含 pwn 关键字的仓库（跳过没有 pwn 字眼的）'
    )
    
    parser.add_argument(
        '--config',
        help='配置文件路径（JSON 格式）',
        default=None
    )
    
    args = parser.parse_args()
    
    # 从配置文件读取配置
    config = {}
    if args.config:
        config = load_config_file(args.config)
    
    # 合并跳过列表（命令行参数优先）
    skip_repos = list(set(args.skip_repos + config.get('skip_repos', [])))
    
    # 创建 dumper 实例
    dumper = CTFArchivesDumper(
        token=args.token,
        output_dir=args.output,
        skip_repos=skip_repos if skip_repos else None,
        only_pwn_repos=args.only_pwn or config.get('only_pwn_repos', False)
    )
    
    # 运行
    try:
        dumper.run(
            clone_repos=not args.no_clone,
            download_releases=not args.no_releases
        )
    except KeyboardInterrupt:
        print("\n[!] 用户中断")
        sys.exit(1)


if __name__ == "__main__":
    main()

