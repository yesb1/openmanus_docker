#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path


def get_daytona_api_key() -> str:
    """通过docker exec命令获取Daytona API Key"""
    try:
        # 检查daytona-server容器是否运行
        result = subprocess.run(
            [
                "docker",
                "ps",
                "--filter",
                "name=daytona-server",
                "--format",
                "{{.Status}}",
            ],
            capture_output=True,
            text=True,
            check=True,
        )

        if "Up" not in result.stdout:
            print("错误: daytona-server容器未运行，请先启动docker-compose服务")
            sys.exit(1)

        # 创建API Key
        print("正在创建Daytona API Key...")
        result = subprocess.run(
            [
                "docker",
                "exec",
                "daytona-server",
                "daytona",
                "api-key",
                "create",
                "openmanus-integration",
            ],
            capture_output=True,
            text=True,
            check=True,
        )

        api_key = result.stdout.strip()
        if not api_key:
            # 如果创建失败，尝试列出现有的API Key
            result = subprocess.run(
                ["docker", "exec", "daytona-server", "daytona", "api-key", "list"],
                capture_output=True,
                text=True,
                check=True,
            )
            # 解析输出获取API Key
            lines = result.stdout.strip().split("\n")
            if len(lines) > 1:  # 跳过表头
                api_key = lines[1].split()[0]

        return api_key

    except subprocess.CalledProcessError as e:
        print(f"执行命令失败: {e.stderr}")
        sys.exit(1)
    except Exception as e:
        print(f"获取API Key失败: {str(e)}")
        sys.exit(1)


def update_env_file(api_key: str):
    """更新.env文件，添加DAYTONA_API_KEY"""
    env_path = Path(".env")
    env_content = ""

    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # 检查是否已存在DAYTONA_API_KEY
        key_exists = False
        for i, line in enumerate(lines):
            if line.startswith("DAYTONA_API_KEY="):
                lines[i] = f"DAYTONA_API_KEY={api_key}\n"
                key_exists = True
                break

        if not key_exists:
            lines.append(f"DAYTONA_API_KEY={api_key}\n")

        env_content = "".join(lines)
    else:
        env_content = f"DAYTONA_API_KEY={api_key}\n"

    with open(env_path, "w", encoding="utf-8") as f:
        f.write(env_content)

    print(f"已更新.env文件，添加DAYTONA_API_KEY")


if __name__ == "__main__":
    # 检查是否已存在DAYTONA_API_KEY环境变量
    existing_key = os.getenv("DAYTONA_API_KEY")
    if existing_key:
        print("DAYTONA_API_KEY 已存在，无需重新生成")
        sys.exit(0)

    # 获取API Key
    api_key = get_daytona_api_key()
    print(f"成功获取API Key: {api_key[:4]}...{api_key[-4:]}")

    # 更新.env文件
    update_env_file(api_key)

    print("Daytona初始化完成")
