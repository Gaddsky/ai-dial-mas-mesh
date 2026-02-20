import os

import uvicorn
from aidial_sdk import DIALApp
from aidial_sdk.chat_completion import ChatCompletion, Request, Response

from task.agents.web_search.web_search_agent import WebSearchAgent
from task.tools.base_tool import BaseTool
from task.tools.deployment.calculations_agent_tool import CalculationsAgentTool
from task.tools.deployment.content_management_agent_tool import ContentManagementAgentTool
from task.tools.mcp.mcp_client import MCPClient
from task.tools.mcp.mcp_tool import MCPTool
from task.utils.constants import DIAL_ENDPOINT, DEPLOYMENT_NAME

_DDG_MCP_URL = os.getenv('DDG_MCP_URL', "http://localhost:8051/mcp")


class WebSearchApplication(ChatCompletion):
    async def chat_completion(self, request: Request, response: Response) -> None:
        tools: list[BaseTool] = [
            CalculationsAgentTool(DIAL_ENDPOINT),
            ContentManagementAgentTool(DIAL_ENDPOINT),
        ]
        mcp_client = await MCPClient.create(_DDG_MCP_URL)
        for mcp_tool_model in await mcp_client.get_tools():
            tools.append(MCPTool(mcp_client, mcp_tool_model))

        with response.create_single_choice() as choice:
            await WebSearchAgent(DIAL_ENDPOINT, tools).handle_request(DEPLOYMENT_NAME, choice, request, response)


app = DIALApp()
agent_app = WebSearchApplication()
app.add_chat_completion(deployment_name="web-search-agent", impl=agent_app)


if __name__ == "__main__":
    uvicorn.run(app, port=5003, host="0.0.0.0")
