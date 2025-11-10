#!/usr/bin/env python3
"""
DeepSeek API CLI 工具
功能完整的命令行接口，支持对话、流式输出、多模型等
"""

import os
import sys
import json
import argparse
import requests
from pathlib import Path
from typing import Optional, Dict, List


class DeepSeekCLI:
    def __init__(self):
        self.config_file = Path.home() / ".deepseek_config.json"
        self.history_file = Path.home() / ".deepseek_history.json"
        self.api_url = "https://api.deepseek.com/chat/completions"
        self.config = self.load_config()

    def load_config(self) -> Dict:
        """加载配置文件"""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, KeyError):
                return {}
        return {}

    def save_config(self) -> None:
        """保存配置到文件"""
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def load_history(self) -> List[Dict]:
        """加载对话历史"""
        if self.history_file.exists():
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, KeyError):
                return []
        return []

    def save_history(self, history: List[Dict]) -> None:
        """保存对话历史"""
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

    def configure_api(self) -> None:
        """配置API密钥"""
        print("🔐 配置DeepSeek API")
        print("请访问 https://platform.deepseek.com/ 获取API密钥")

        api_key = input("请输入您的API密钥: ").strip()

        if not api_key:
            print("❌ API密钥不能为空")
            return

        self.config["api_key"] = api_key
        self.save_config()
        print(f"✅ API密钥已保存到 {self.config_file}")

    def get_available_models(self) -> List[str]:
        """返回可用模型列表"""
        return ["deepseek-chat", "deepseek-coder", "deepseek-math"]

    def send_request(
        self,
        prompt: str,
        model: str = "deepseek-chat",
        temperature: float = 0.7,
        stream: bool = False,
    ) -> str:
        """发送请求到DeepSeek API"""
        if "api_key" not in self.config:
            raise ValueError("未找到API配置，请先运行配置命令")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config['api_key']}",
        }

        data = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": 4096,
            "stream": stream,
        }

        try:
            if stream:
                return self._stream_response(data, headers)
            else:
                return self._normal_response(data, headers)
        except requests.exceptions.RequestException as e:
            raise Exception(f"网络请求失败: {e}")

    def _normal_response(self, data: Dict, headers: Dict) -> str:
        """处理非流式响应"""
        response = requests.post(self.api_url, json=data, headers=headers, timeout=30)
        response.raise_for_status()

        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _stream_response(self, data: Dict, headers: Dict) -> str:
        """处理流式响应"""
        full_response = ""

        response = requests.post(
            self.api_url, json=data, headers=headers, timeout=30, stream=True
        )
        response.raise_for_status()

        print("🤖 ", end="", flush=True)

        for line in response.iter_lines():
            if line:
                line = line.decode("utf-8")
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break

                    try:
                        data_json = json.loads(data_str)
                        if "choices" in data_json and len(data_json["choices"]) > 0:
                            delta = data_json["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                print(content, end="", flush=True)
                                full_response += content
                    except json.JSONDecodeError:
                        continue

        print()  # 换行
        return full_response

    def chat_mode(self, model: str, temperature: float, stream: bool) -> None:
        """进入对话模式"""
        history = self.load_history()

        print("💬 进入对话模式 (输入 'quit' 退出, 'clear' 清空对话)")
        print("=" * 50)

        while True:
            try:
                user_input = input("\n👤 ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ["quit", "exit", "退出"]:
                    break

                if user_input.lower() in ["clear", "清空"]:
                    history.clear()
                    self.save_history(history)
                    print("🗑️  对话历史已清空")
                    continue

                # 添加到历史
                history.append({"role": "user", "content": user_input})

                print("🤖 ", end="", flush=True)

                # 准备消息
                messages = history.copy()

                # 发送请求
                response = self._chat_request(messages, model, temperature, stream)

                # 添加助手回复到历史
                history.append({"role": "assistant", "content": response})

                # 保存历史（限制长度）
                if len(history) > 20:  # 保留最近10轮对话
                    history = history[-20:]
                self.save_history(history)

            except KeyboardInterrupt:
                print("\n\n👋 再见！")
                break
            except Exception as e:
                print(f"\n❌ 错误: {e}")

    def _chat_request(
        self, messages: List[Dict], model: str, temperature: float, stream: bool
    ) -> str:
        """发送对话请求"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config['api_key']}",
        }

        data = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 4096,
            "stream": stream,
        }

        if stream:
            return self._stream_chat_response(data, headers)
        else:
            return self._normal_chat_response(data, headers)

    def _normal_chat_response(self, data: Dict, headers: Dict) -> str:
        """普通对话响应"""
        response = requests.post(self.api_url, json=data, headers=headers, timeout=30)
        response.raise_for_status()

        result = response.json()
        content = result["choices"][0]["message"]["content"]
        print(content)
        return content

    def _stream_chat_response(self, data: Dict, headers: Dict) -> str:
        """流式对话响应"""
        full_response = ""

        response = requests.post(
            self.api_url, json=data, headers=headers, timeout=30, stream=True
        )
        response.raise_for_status()

        for line in response.iter_lines():
            if line:
                line = line.decode("utf-8")
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break

                    try:
                        data_json = json.loads(data_str)
                        if "choices" in data_json and len(data_json["choices"]) > 0:
                            delta = data_json["choices"][0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                print(content, end="", flush=True)
                                full_response += content
                    except json.JSONDecodeError:
                        continue

        print()  # 换行
        return full_response

    def show_history(self) -> None:
        """显示对话历史"""
        history = self.load_history()

        if not history:
            print("📝 没有对话历史")
            return

        print("📝 对话历史:")
        print("=" * 50)

        for i, message in enumerate(history, 1):
            role_icon = "👤" if message["role"] == "user" else "🤖"
            content_preview = (
                message["content"][:50] + "..."
                if len(message["content"]) > 50
                else message["content"]
            )
            print(f"{i}. {role_icon} {content_preview}")

    def clear_history(self) -> None:
        """清空对话历史"""
        self.save_history([])
        print("🗑️  对话历史已清空")


def main():
    parser = argparse.ArgumentParser(description="DeepSeek API CLI 工具")
    parser.add_argument("message", nargs="?", help="要发送的消息")
    parser.add_argument("-c", "--config", action="store_true", help="配置API密钥")
    parser.add_argument(
        "-m", "--model", default="deepseek-chat", help="选择模型 (默认: deepseek-chat)"
    )
    parser.add_argument(
        "-t", "--temperature", type=float, default=0.7, help="温度参数 (默认: 0.7)"
    )
    parser.add_argument("-s", "--stream", action="store_true", help="使用流式输出")
    parser.add_argument("-f", "--file", help="从文件读取输入")
    parser.add_argument("--chat", action="store_true", help="进入对话模式")
    parser.add_argument("--history", action="store_true", help="显示对话历史")
    parser.add_argument("--clear-history", action="store_true", help="清空对话历史")
    parser.add_argument("--models", action="store_true", help="显示可用模型")

    args = parser.parse_args()
    cli = DeepSeekCLI()

    try:
        # 配置模式
        if args.config:
            cli.configure_api()
            return

        # 显示模型列表
        if args.models:
            print("🛠️  可用模型:")
            for model in cli.get_available_models():
                print(f"  - {model}")
            return

        # 显示历史
        if args.history:
            cli.show_history()
            return

        # 清空历史
        if args.clear_history:
            cli.clear_history()
            return

        # 对话模式
        if args.chat:
            cli.chat_mode(args.model, args.temperature, args.stream)
            return

        # 文件输入
        if args.file:
            if not os.path.exists(args.file):
                print(f"❌ 文件不存在: {args.file}")
                return
            with open(args.file, "r", encoding="utf-8") as f:
                prompt = f.read().strip()
        elif args.message:
            prompt = args.message
        else:
            # 交互式输入
            prompt = input("💭 请输入消息: ").strip()
            if not prompt:
                return

        # 发送请求
        cli_prompt = "你是一个mac或者linux端的cli工具，请基于此前提进行回答，并且请直接回答要点，避免答案冗长。"
        response = cli.send_request(
            cli_prompt + prompt, args.model, args.temperature, args.stream
        )

        # 如果不是流式输出，打印结果
        if not args.stream:
            print(f"🤖 {response}")

    except KeyboardInterrupt:
        print("\n\n👋 再见！")
    except Exception as e:
        print(f"❌ 错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
