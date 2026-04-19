from typing import Dict

from app.tool.base import BaseTool
from app.tool.daytona_runtime import execute_code


class PythonExecute(BaseTool):
    """A tool for executing Python code with timeout and safety restrictions."""

    name: str = "python_execute"
    description: str = (
        "Executes Python code string. Note: Only print outputs are visible, function return values are not captured. Use print statements to see results."
    )
    parameters: dict = {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "The Python code to execute.",
            },
        },
        "required": ["code"],
    }

    async def execute(
        self,
        code: str,
        timeout: int = 5,
    ) -> Dict:
        """
        Executes the provided Python code in Daytona sandbox environment.

        Args:
            code (str): The Python code to execute.
            timeout (int): Execution timeout in seconds (currently not used for Daytona execution)

        Returns:
            Dict: Contains 'output' with execution output or error message and 'success' status.
        """
        try:
            output = execute_code(code)
            return {
                "observation": output,
                "success": not (
                    "代码执行失败" in output
                    or "STDERR:" in output
                    or "Exit code:" in output
                ),
            }
        except Exception as e:
            return {"observation": f"Execution failed: {str(e)}", "success": False}
