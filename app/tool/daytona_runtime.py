import time
from typing import Optional

import tiktoken
from daytona_sdk import CreateSandboxFromImageParams, Daytona, DaytonaConfig
from daytona_sdk.common.errors import DaytonaConflictError
from loguru import logger

from app.config import config

# 初始化token编码器
TOKEN_ENCODER = tiktoken.get_encoding("cl100k_base")
MAX_OUTPUT_TOKENS = 2000  # 最大输出token数


class DaytonaRuntime:
    def __init__(self):
        daytona_settings = config.daytona
        self.server_url = daytona_settings.daytona_server_url
        self.api_key = daytona_settings.daytona_api_key
        self.target = daytona_settings.daytona_target
        self.client: Optional[Daytona] = None
        self.sandbox = None
        self._initialize()

    def _initialize(self):
        """初始化Daytona客户端和工作区"""
        try:
            if not self.api_key:
                logger.error("DAYTONA_API_KEY 环境变量未设置")
                raise ValueError("DAYTONA_API_KEY is required")

            daytona_config = DaytonaConfig(
                api_key=self.api_key,
                server_url=self.server_url,
                target=self.target,
            )
            self.client = Daytona(daytona_config)

            # 检查是否存在manus-workspace沙箱
            sandboxes = self.client.list()

            # 处理返回的PaginatedSandboxes对象，取items属性作为沙箱列表
            if hasattr(sandboxes, "items"):
                sandboxes = sandboxes.items
            # 处理返回的tuple结构，取第一个元素为沙箱列表
            elif isinstance(sandboxes, tuple):
                sandboxes = sandboxes[0]

            # 严格处理列表中的每个元素，只保留有效的沙箱对象
            processed_sandboxes = []
            for sb in sandboxes:
                # 处理tuple类型的元素
                if isinstance(sb, tuple):
                    sb = sb[0]
                # 只保留有name属性的对象，过滤字符串等无效类型
                if hasattr(sb, "name"):
                    processed_sandboxes.append(sb)
            existing_sandbox = next(
                (sb for sb in processed_sandboxes if sb.name == "manus-workspace"), None
            )

            if existing_sandbox:
                logger.info("找到现有沙箱: manus-workspace")
                self.sandbox = existing_sandbox
            else:
                logger.info("创建新沙箱: manus-workspace")
                params = CreateSandboxFromImageParams(
                    name="manus-workspace",
                    image="daytonaio/workspace-project:latest",
                    public=True,
                    env={"PYTHONUNBUFFERED": "1"},
                )
                try:
                    create_result = self.client.create(params)
                    self.sandbox = (
                        create_result[0]
                        if isinstance(create_result, tuple)
                        else create_result
                    )
                except DaytonaConflictError:
                    logger.info("沙箱已存在，重试获取中...")
                    # 重试5次，每次间隔1秒（增加重试次数和优化逻辑）
                    for retry in range(5):
                        try:
                            # 重新获取沙箱列表
                            sandboxes = self.client.list()

                            # 处理返回的PaginatedSandboxes对象，取items属性作为沙箱列表
                            if hasattr(sandboxes, "items"):
                                sandboxes = sandboxes.items
                            elif isinstance(sandboxes, tuple):
                                sandboxes = sandboxes[0]

                            # 重新处理沙箱列表
                            processed_sandboxes = []
                            for sb in sandboxes:
                                if isinstance(sb, tuple):
                                    sb = sb[0]
                                if hasattr(sb, "name"):
                                    processed_sandboxes.append(sb)

                            self.sandbox = next(
                                (
                                    sb
                                    for sb in processed_sandboxes
                                    if sb.name == "manus-workspace"
                                ),
                                None,
                            )
                            if self.sandbox:
                                logger.info(f"第{retry+1}次重试成功，找到沙箱")
                                break
                        except Exception as retry_e:
                            logger.warning(f"第{retry+1}次重试失败: {str(retry_e)}")
                        time.sleep(1)

                    if not self.sandbox:
                        logger.error("=" * 80)
                        logger.error("错误：沙箱 'manus-workspace' 已存在但无法获取！")
                        logger.error("请手动执行以下操作解决：")
                        logger.error("1. 打开 Daytona Dashboard: http://localhost:3000")
                        logger.error("2. 找到名为 'manus-workspace' 的沙箱并删除它")
                        logger.error("3. 重新运行本服务")
                        logger.error("=" * 80)
                        raise RuntimeError("沙箱冲突，请手动删除后重试")

            # 处理沙箱可能为tuple的情况
            if isinstance(self.sandbox, tuple):
                self.sandbox = self.sandbox[0]

            # 启动沙箱
            if self.sandbox.state != "running":
                logger.info("启动沙箱...")
                start_result = self.client.start(self.sandbox)
                if isinstance(start_result, tuple):
                    self.sandbox = start_result[0]

                # 等待沙箱完全启动，最多等待60秒
                logger.info("等待沙箱启动完成...")
                max_wait = 60
                start_time = time.time()
                while time.time() - start_time < max_wait:
                    # 刷新沙箱状态
                    sandboxes = self.client.list()
                    if hasattr(sandboxes, "items"):
                        sandboxes = sandboxes.items
                    elif isinstance(sandboxes, tuple):
                        sandboxes = sandboxes[0]

                    # 找到当前沙箱
                    current_sandbox = next(
                        (sb for sb in sandboxes if sb.name == "manus-workspace"), None
                    )

                    if current_sandbox and "STARTED" in str(current_sandbox.state):
                        self.sandbox = current_sandbox
                        logger.info(f"✅ 沙箱启动成功，状态: {current_sandbox.state}")
                        break

                    elapsed = int(time.time() - start_time)
                    logger.info(
                        f"⏳ 等待沙箱启动中... 已等待 {elapsed}/{max_wait} 秒，当前状态: {current_sandbox.state if current_sandbox else 'unknown'}"
                    )
                    time.sleep(2)
                else:
                    logger.error("❌ 沙箱启动超时，超过60秒仍未启动成功")
                    raise RuntimeError("沙箱启动超时，请检查Daytona服务状态")

        except Exception as e:
            logger.error(f"Daytona初始化失败: {str(e)}")
            raise

    def _truncate_output(self, output: str) -> str:
        """截断输出内容以符合token限制"""
        tokens = TOKEN_ENCODER.encode(output)
        if len(tokens) <= MAX_OUTPUT_TOKENS:
            return output

        logger.warning(
            f"输出内容过长 ({len(tokens)} tokens)，将截断为 {MAX_OUTPUT_TOKENS} tokens"
        )
        truncated_tokens = tokens[:MAX_OUTPUT_TOKENS]
        truncated_output = TOKEN_ENCODER.decode(truncated_tokens)
        return truncated_output + "\n\n[输出已截断，内容过长]"

    def execute_code(self, code: str) -> str:
        """在Daytona沙箱中执行Python代码"""
        if not self.client or not self.sandbox:
            raise RuntimeError("Daytona运行时未初始化")

        try:
            # 在沙箱中创建临时Python文件
            file_path = "/tmp/execute_code.py"
            # 写入文件
            self.sandbox.files.write(path=file_path, content=code)

            # 执行代码
            logger.info("在Daytona沙箱中执行代码...")
            execution_result = self.sandbox.process.exec(
                command=f"python {file_path}",
                workdir="/tmp",
            )

            # 组合输出
            output = ""
            if execution_result.stdout:
                output += execution_result.stdout
            if execution_result.stderr:
                output += f"\nSTDERR:\n{execution_result.stderr}"
            if execution_result.exit_code != 0:
                output += f"\nExit code: {execution_result.exit_code}"

            # 截断输出
            output = self._truncate_output(output.strip())

            return output

        except Exception as e:
            error_msg = f"代码执行失败: {str(e)}"
            logger.error(error_msg)
            return error_msg


# 全局实例
daytona_runtime = DaytonaRuntime()


def execute_code(code: str) -> str:
    """对外暴露的执行代码函数"""
    return daytona_runtime.execute_code(code)
