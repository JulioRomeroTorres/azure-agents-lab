"""
Extractor para Azure AI Foundry SDK.

Maneja responses del SDK de OpenAI usado con Azure AI Foundry,
específicamente los objetos retornados por responses.create().
"""
from typing import Any

from telemetry.extractors.base import BaseExtractor, ResponseMetadata


class FoundryExtractor(BaseExtractor):
    """
    Extractor para Azure AI Foundry SDK.
    
    Estructura esperada del response:
        response.id                     # "resp_abc123..."
        response.usage.input_tokens     # 500
        response.usage.output_tokens    # 50
        response.usage.input_tokens_details.cached_tokens
        response.usage.output_tokens_details.reasoning_tokens
        response.output                 # Lista de items
        response.output[0].type         # "function_call" | "message"
    """
    
    @property
    def name(self) -> str:
        return "foundry"
    
    def can_extract(self, response: Any) -> bool:
        """
        Detecta si es un response de Foundry SDK.
        
        Foundry responses tienen:
        - .usage con .input_tokens (no prompt_tokens)
        - .output como lista de items
        - .id como string
        """
        if not hasattr(response, 'usage'):
            return False
        
        usage = getattr(response, 'usage', None)
        if usage is None:
            return False
        
        # Foundry usa input_tokens, no prompt_tokens
        has_input_tokens = hasattr(usage, 'input_tokens')
        has_output = hasattr(response, 'output')
        
        return has_input_tokens and has_output
    
    def extract(self, response: Any) -> ResponseMetadata:
        """Extrae metadata del response de Foundry SDK."""
        metadata = ResponseMetadata()
        
        # Response ID
        metadata.response_id = getattr(response, 'id', None)
        
        # Tokens básicos
        usage = getattr(response, 'usage', None)
        if usage:
            metadata.input_tokens = getattr(usage, 'input_tokens', 0) or 0
            metadata.output_tokens = getattr(usage, 'output_tokens', 0) or 0
            
            # Cached tokens (en input_tokens_details)
            input_details = getattr(usage, 'input_tokens_details', None)
            if input_details:
                metadata.cached_tokens = getattr(input_details, 'cached_tokens', 0) or 0
            
            # Reasoning tokens (en output_tokens_details)
            output_details = getattr(usage, 'output_tokens_details', None)
            if output_details:
                metadata.reasoning_tokens = getattr(output_details, 'reasoning_tokens', 0) or 0
        
        # Analizar output para function calls
        output_items = getattr(response, 'output', []) or []
        for item in output_items:
            item_type = getattr(item, 'type', None)
            if item_type == 'function_call':
                metadata.response_type = "function_call"
                func_name = getattr(item, 'name', None) or 'unknown'
                metadata.function_calls.append(func_name)
        
        return metadata
