"""
Cliente para interactuar con agentes de Azure AI Foundry.
"""
import json
from typing import Any

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

import config
from tools import REGISTRY


class AgentClient:
    """Cliente para enviar mensajes a un agente."""
    
    def __init__(self, agent_name: str = None, tools: dict[str, callable] = None):
        self.agent_name = agent_name or config.AGENT_NAME
        self.tools = tools or REGISTRY
        
        self._project = AIProjectClient(
            endpoint=config.ENDPOINT,
            credential=DefaultAzureCredential(),
        )
        self._openai = self._project.get_openai_client()
    
    def send(self, conversation_id: str, message: str) -> str:
        """Envía un mensaje y procesa tools hasta obtener respuesta de texto."""
        response = self._call_agent(conversation_id, message)
        return self._process_response(conversation_id, response)
    
    def _call_agent(self, conversation_id: str, input_data) -> Any:
        """Llama al agente."""
        response = self._openai.responses.create(
            conversation=conversation_id,
            input=input_data,
            extra_body={"agent": {"name": self.agent_name, "type": "agent_reference"}},
        )
        return response
    
    def _process_response(self, conversation_id: str, response) -> str:
        """Procesa respuesta recursivamente."""
        function_calls = [item for item in response.output if item.type == "function_call"]
        
        if not function_calls:
            return response.output_text
        
        tool_outputs = [
            {
                "type": "function_call_output",
                "call_id": fc.call_id,
                "output": self._execute_tool(fc.name, fc.arguments, conversation_id),
            }
            for fc in function_calls
        ]
        
        response = self._call_agent(conversation_id, tool_outputs)
        return self._process_response(conversation_id, response)
    
    def _execute_tool(self, name: str, arguments: str, conversation_id: str) -> str:
        """Ejecuta un tool."""
        func = self.tools.get(name)
        
        if not func:
            return json.dumps({"error": f"Tool '{name}' no encontrada"})
        
        args = json.loads(arguments) if arguments else {}
        
        if name in ("search_templates", "render_template"):
            args["conversation_id"] = conversation_id
        
        result = func(**args)
        
        if isinstance(result, (dict, list)):
            return json.dumps(result, ensure_ascii=False)
        return str(result) if result is not None else ""
