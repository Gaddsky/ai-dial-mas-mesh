from task.agents.base_agent import BaseAgent
from task.agents.web_search._prompts import SYSTEM_PROMPT
from task.tools.base_tool import BaseTool


class WebSearchAgent(BaseAgent):
    def __init__(self, endpoint: str, tools: list[BaseTool]):
        super().__init__(endpoint, SYSTEM_PROMPT, tools)
