from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class CalculationsAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "calculations-agent"

    @property
    def description(self) -> str:
        return (
            "An agent capable of performing calculations, "
            "executing Python code using the Python Code Interpreter "
            "tool, and generating bar charts from data."
        )
