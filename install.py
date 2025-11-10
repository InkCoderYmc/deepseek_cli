#!/usr/bin/env python3
"""
安装脚本 - 自动安装依赖并设置deepseek-cli为全局命令
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def check_and_install_dependencies():
    """检查并安装依赖"""
    required_packages = ["requests"]
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} 已安装")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} 未安装")

    if missing_packages:
        print(f"📦 正在安装缺失的依赖: {', '.join(missing_packages)}")
        try:
            # 尝试使用 pip3
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install"] + missing_packages
            )
            print("✅ 依赖安装成功")
        except subprocess.CalledProcessError:
            print("❌ 依赖安装失败，请手动运行: pip3 install requests")
            return False

    return True


def install_cli():
    """安装CLI工具"""
    if not check_and_install_dependencies():
        print("❌ 依赖安装失败，无法继续安装")
        return

    script_path = Path(__file__).parent / "deepseek_cli.py"

    if not script_path.exists():
        print("❌ 找不到 deepseek_cli.py 文件")
        print("💡 请确保在脚本所在目录运行安装命令")
        return

    # 确定安装目录
    if os.name == "nt":  # Windows
        install_dir = Path(os.environ.get("APPDATA")) / "Python" / "Scripts"
        if not install_dir.exists():
            install_dir = (
                Path(os.environ.get("LOCALAPPDATA")) / "Programs" / "Python" / "Scripts"
            )
    else:  # Linux/macOS
        # 首先尝试用户本地 bin 目录
        user_bin = Path.home() / ".local" / "bin"
        if user_bin.exists():
            install_dir = user_bin
        else:
            install_dir = Path("/usr/local/bin")

    # 创建目录（如果不存在）
    install_dir.mkdir(parents=True, exist_ok=True)

    # 安装路径
    if os.name == "nt":
        install_path = install_dir / "deepseek.exe"
    else:
        install_path = install_dir / "deepseek"

    try:
        # 复制文件
        shutil.copy2(script_path, install_path)

        # 设置执行权限 (Unix-like systems)
        if os.name != "nt":
            os.chmod(install_path, 0o755)

        print(f"✅ 安装成功！")
        print(f"📁 安装位置: {install_path}")

        # 检查是否在 PATH 中
        path_dirs = os.environ.get("PATH", "").split(os.pathsep)
        if install_dir not in [Path(d) for d in path_dirs]:
            print("⚠️  注意: 安装目录不在 PATH 环境变量中")
            if os.name != "nt":
                print("💡 请将以下内容添加到 ~/.bashrc 或 ~/.zshrc:")
                print(f'export PATH="$HOME/.local/bin:$PATH"')

        print("\n🎯 使用方法:")
        print("  deepseek --config                    # 配置API密钥")
        print("  deepseek '你好'                      # 单次对话")
        print("  deepseek --chat                     # 对话模式")

    except PermissionError:
        print("❌ 权限不足，请使用sudo运行安装脚本")
        if os.name != "nt":
            print("💡 尝试: sudo python3 install_with_deps.py")
    except Exception as e:
        print(f"❌ 安装失败: {e}")


if __name__ == "__main__":
    install_cli()
