import json
from abc import ABC, abstractmethod
from copy import deepcopy
from typing import Any

from aidial_client import AsyncDial
from aidial_sdk.chat_completion import Message, Role, CustomContent, Stage, Attachment
from pydantic import StrictStr

from task.tools.base_tool import BaseTool
from task.tools.models import ToolCallParams
from task.utils.stage import StageProcessor


class BaseAgentTool(BaseTool, ABC):

    def __init__(self, endpoint: str):
        self.endpoint = endpoint

    @property
    @abstractmethod
    def deployment_name(self) -> str:
        pass

    @property
    def name(self):
        return self.deployment_name.replace("-", "_")

    @property
    def parameters(self) -> dict[str, Any]:
        agent_name = " ".join(w.capitalize() for w in self.deployment_name.split("-"))
        return {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": f"The query or instruction to send to the {agent_name}."
                },
                "propagate_history": {
                    "type": "boolean",
                    "default": False,
                    "description": (
                        f"Whether to include previous conversation history between the current agent and {agent_name}. "
                        f"When `true`, the {agent_name} will have access to prior exchanges for context continuity. "
                        "When `false`, each call starts fresh without historical context. "
                        "Note: Only the conversation history between these two agents is shared; interactions with other agents are never included. "
                        "Note2: Should be set to `true` only when the `prompt` lacks sufficient context and the required context exists in the conversation history."
                    )
                },
            },
            "required": [
                "prompt"
            ]
        }

    async def _execute(self, tool_call_params: ToolCallParams) -> str | Message:
        stage = tool_call_params.stage
        arguments = json.loads(tool_call_params.tool_call.function.arguments)
        if prompt := arguments.pop("prompt", None):
            stage.append_name(f": {prompt}")

        client = AsyncDial(base_url=self.endpoint, api_key=tool_call_params.api_key, api_version='2025-01-01-preview')
        chunks = await client.chat.completions.create(
            messages=self._prepare_messages(tool_call_params),
            stream=True,
            deployment_name=self.deployment_name,
            extra_body={"custom_fields": {"configuration": arguments}},
            extra_headers={"x-conversation-id": tool_call_params.conversation_id},
        )

        content = []
        custom_content: CustomContent = CustomContent(attachments=[])
        stages_map: dict[int, Stage] = {}
        async for chunk in chunks:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                stage.append_content(delta.content)
                content.append(delta.content)
            if not (cc := delta.custom_content):
                continue

            if cc.attachments:
                custom_content.attachments.extend(cc.attachments)
            if cc.state:
                custom_content.state = cc.state
            cc_dict = cc.dict(exclude_none=True)
            if not (stages := cc_dict.get("stages")):
                continue
            for stg in stages:
                idx = stg["index"]
                if not (opened_stg := stages_map.get(idx)):
                    stages_map[idx] = StageProcessor.open_stage(tool_call_params.choice, stg.get("name"))
                    continue

                if stg_name := stg.get("name"):
                    opened_stg.append_name(stg_name)
                elif stg_content := stg.get("content"):
                    opened_stg.append_content(stg_content)
                elif stg_attachments := stg.get("attachments"):
                    for stg_attachment in stg_attachments:
                        opened_stg.add_attachment(Attachment(**stg_attachment))
                elif stg.get("status") == 'completed':
                    StageProcessor.close_stage_safely(stages_map[idx])

        for stg in stages_map.values():
            StageProcessor.close_stage_safely(stg)
        for attachment in custom_content.attachments:
            tool_call_params.choice.add_attachment(Attachment(**attachment.model_dump(exclude_none=True)))

        return Message(
            role=Role.TOOL,
            content=StrictStr("".join(content)),
            custom_content=custom_content,
            tool_call_id=StrictStr(tool_call_params.tool_call.id),
        )

    def _prepare_messages(self, tool_call_params: ToolCallParams) -> list[dict[str, Any]]:
        arguments = json.loads(tool_call_params.tool_call.function.arguments)
        prompt = arguments["prompt"]
        propagate_history = bool(arguments.get("propagate_history", False))
        messages = []
        if propagate_history:
            for idx, msg in enumerate(tool_call_params.messages):
                if msg.role == Role.ASSISTANT and msg.custom_content and msg.custom_content.state:
                    msg_state = msg.custom_content.state
                    if msg_state.get(self.name):
                        messages.append(tool_call_params.messages[idx - 1].model_dump(exclude_none=True))
                        copied_msg = deepcopy(msg)
                        copied_msg.custom_content.state = msg_state.get(self.name)
                        messages.append(copied_msg.model_dump(exclude_none=True))

        custom_content = tool_call_params.messages[-1].custom_content
        messages.append(
            {
                "role": "user",
                "content": prompt,
                "custom_content": custom_content.model_dump(exclude_none=True) if custom_content else None,
            }
        )
        return messages
