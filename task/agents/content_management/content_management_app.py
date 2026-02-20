import uvicorn
from aidial_sdk import DIALApp
from aidial_sdk.chat_completion import ChatCompletion, Request, Response

from task.agents.content_management.content_management_agent import ContentManagementAgent
from task.agents.content_management.tools.files.file_content_extraction_tool import FileContentExtractionTool
from task.agents.content_management.tools.rag.document_cache import DocumentCache
from task.agents.content_management.tools.rag.rag_tool import RagTool
from task.tools.base_tool import BaseTool
from task.tools.deployment.calculations_agent_tool import CalculationsAgentTool
from task.tools.deployment.web_search_agent_tool import WebSearchAgentTool
from task.utils.constants import DIAL_ENDPOINT, DEPLOYMENT_NAME


class ContentManagementApplication(ChatCompletion):
    async def chat_completion(self, request: Request, response: Response) -> None:
        tools = [
            FileContentExtractionTool(DIAL_ENDPOINT),
            RagTool(DIAL_ENDPOINT, DEPLOYMENT_NAME, DocumentCache.create()),
            WebSearchAgentTool(DIAL_ENDPOINT),
            CalculationsAgentTool(DIAL_ENDPOINT),
        ]
        with response.create_single_choice() as choice:
            await ContentManagementAgent(DIAL_ENDPOINT, tools).handle_request(DEPLOYMENT_NAME, choice, request, response)


app = DIALApp()
agent_app = ContentManagementApplication()
app.add_chat_completion(deployment_name="content-management-agent", impl=agent_app)


if __name__ == "__main__":
    uvicorn.run(app, port=5002, host="0.0.0.0")
