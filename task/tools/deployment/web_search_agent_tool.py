from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class WebSearchAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "web-search-agent"

    @property
    def description(self) -> str:
        return (
            "An agent that conducts advanced web searches "
            "for up-to-date information, verifies facts, "
            "and synthesizes data from multiple sources."
        )
