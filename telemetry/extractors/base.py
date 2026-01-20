"""
Base classes para extractores de metadata de respuestas.

Este módulo define la estructura común para extraer metadata
de diferentes frameworks de agentes (Foundry, Microsoft Agent Framework, etc).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional, List


@dataclass
class ResponseMetadata:
    """
    Estructura normalizada de metadata de respuesta.
    
    Agnóstica al framework - todos los extractores producen este formato.
    
    Attributes:
        response_id: ID único de la respuesta del LLM
        input_tokens: Tokens de entrada (prompt)
        output_tokens: Tokens de salida (completion)
        cached_tokens: Tokens cacheados (si el modelo soporta)
        reasoning_tokens: Tokens de razonamiento (modelos o1)
        response_type: "message" o "function_call"
        function_calls: Lista de nombres de funciones llamadas
        model_id: ID del modelo usado (si disponible)
    """
    response_id: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    reasoning_tokens: int = 0
    response_type: str = "message"
    function_calls: List[str] = field(default_factory=list)
    model_id: Optional[str] = None
    
    @property
    def total_tokens(self) -> int:
        """Total de tokens (input + output)."""
        return self.input_tokens + self.output_tokens


class BaseExtractor(ABC):
    """
    Clase base abstracta para extractores de metadata.
    
    Cada framework soportado implementa su propio extractor que:
    1. Detecta si puede procesar un response dado
    2. Extrae los datos y los normaliza a ResponseMetadata
    
    Example:
        class MyFrameworkExtractor(BaseExtractor):
            @property
            def name(self) -> str:
                return "my_framework"
            
            def can_extract(self, response) -> bool:
                return hasattr(response, 'my_special_attr')
            
            def extract(self, response) -> ResponseMetadata:
                return ResponseMetadata(
                    input_tokens=response.tokens.input,
                    output_tokens=response.tokens.output,
                )
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """
        Nombre identificador del framework.
        
        Returns:
            Nombre único del framework (ej: "foundry", "agent_framework")
        """
        pass
    
    @abstractmethod
    def can_extract(self, response: Any) -> bool:
        """
        Determina si este extractor puede procesar el response dado.
        
        Debe ser una verificación rápida basada en atributos del objeto.
        
        Args:
            response: Objeto de respuesta de cualquier tipo
            
        Returns:
            True si puede extraer, False si no es compatible
        """
        pass
    
    @abstractmethod
    def extract(self, response: Any) -> ResponseMetadata:
        """
        Extrae metadata normalizada del response.
        
        Solo llamar si can_extract() retornó True.
        
        Args:
            response: Objeto de respuesta compatible
            
        Returns:
            ResponseMetadata con los datos normalizados
        """
        pass
