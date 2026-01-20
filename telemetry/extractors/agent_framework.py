"""
Extractor para Microsoft Agent Framework.

Maneja responses del Microsoft Agent Framework (AgentRunResponse),
el framework unificado que reemplaza Semantic Kernel y AutoGen.
"""
from typing import Any

from telemetry.extractors.base import BaseExtractor, ResponseMetadata


class AgentFrameworkExtractor(BaseExtractor):
    """
    Extractor para Microsoft Agent Framework.
    
    Estructura esperada del response (AgentRunResponse):
        response.response_id        # ID único de respuesta
        response.usage_details      # Contiene prompt_tokens, completion_tokens
        response.messages           # Lista de ChatMessageContent
        response.text               # Contenido de texto agregado
        response.value              # Structured output si aplica
    """
    
    @property
    def name(self) -> str:
        return "agent_framework"
    
    def can_extract(self, response: Any) -> bool:
        """
        Detecta si es un response de Microsoft Agent Framework.
        
        AgentRunResponse tiene:
        - .usage_details (no .usage)
        - .messages como lista
        - .response_id (no .id)
        """
        has_usage_details = hasattr(response, 'usage_details')
        has_messages = hasattr(response, 'messages')
        
        return has_usage_details and has_messages
    
    def extract(self, response: Any) -> ResponseMetadata:
        """Extrae metadata del AgentRunResponse."""
        metadata = ResponseMetadata()
        
        # Response ID
        metadata.response_id = getattr(response, 'response_id', None)
        
        # usage_details tiene prompt_tokens, completion_tokens
        usage = getattr(response, 'usage_details', None)
        if usage:
            # Puede ser objeto o diccionario
            if hasattr(usage, 'prompt_tokens'):
                # Es un objeto
                metadata.input_tokens = getattr(usage, 'prompt_tokens', 0) or 0
                metadata.output_tokens = getattr(usage, 'completion_tokens', 0) or 0
            elif isinstance(usage, dict):
                # Es un diccionario
                metadata.input_tokens = usage.get('prompt_tokens', 0) or 0
                metadata.output_tokens = usage.get('completion_tokens', 0) or 0
        
        # Model ID si está disponible
        metadata.model_id = getattr(response, 'model', None)
        
        # Analizar messages para detectar function calls
        messages = getattr(response, 'messages', []) or []
        for msg in messages:
            # ChatMessageContent tiene items
            items = getattr(msg, 'items', []) or []
            for item in items:
                item_type = type(item).__name__
                # FunctionCallContent, FunctionResultContent
                if 'FunctionCall' in item_type:
                    metadata.response_type = "function_call"
                    func_name = (
                        getattr(item, 'name', None) or 
                        getattr(item, 'function_name', None) or 
                        'unknown'
                    )
                    metadata.function_calls.append(func_name)
        
        return metadata
