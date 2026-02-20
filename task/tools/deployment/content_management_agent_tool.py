from typing import Any

from task.tools.deployment.base_agent_tool import BaseAgentTool


class ContentManagementAgentTool(BaseAgentTool):

    @property
    def deployment_name(self) -> str:
        return "content-management-agent"

    @property
    def description(self) -> str:
        return (
            "An agent designed to work with files, "
            "capable of extracting and analyzing file content, "
            "and performing RAG searches within the files."
        )
