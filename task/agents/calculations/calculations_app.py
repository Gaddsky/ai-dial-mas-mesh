import os

import uvicorn
from aidial_sdk import DIALApp
from aidial_sdk.chat_completion import ChatCompletion, Request, Response

from task.agents.calculations.calculations_agent import CalculationsAgent
from task.agents.calculations.tools.simple_calculator_tool import SimpleCalculatorTool
from task.tools.base_tool import BaseTool
from task.agents.calculations.tools.py_interpreter.python_code_interpreter_tool import PythonCodeInterpreterTool
from task.tools.deployment.content_management_agent_tool import ContentManagementAgentTool
from task.tools.deployment.web_search_agent_tool import WebSearchAgentTool
from task.utils.constants import DIAL_ENDPOINT, DEPLOYMENT_NAME


class CalculationsApplication(ChatCompletion):
    async def chat_completion(self, request: Request, response: Response) -> None:
        tools = [
            SimpleCalculatorTool(),
            ContentManagementAgentTool(DIAL_ENDPOINT),
            WebSearchAgentTool(DIAL_ENDPOINT),
            await PythonCodeInterpreterTool.create("http://localhost:8050/mcp", "execute_code", DIAL_ENDPOINT),
        ]
        with response.create_single_choice() as choice:
            await CalculationsAgent(DIAL_ENDPOINT, tools).handle_request(DEPLOYMENT_NAME, choice, request, response)


app = DIALApp()
agent_app = CalculationsApplication()
app.add_chat_completion(deployment_name="calculations-agent", impl=agent_app)


if __name__ == "__main__":
    uvicorn.run(app, port=5001, host="0.0.0.0")
