"""
Extractores de metadata para diferentes frameworks de agentes.

Este módulo proporciona auto-detección de frameworks y extracción
normalizada de metadata de respuestas.

Uso:
    from telemetry.extractors import extract_metadata
    
    # Auto-detecta el framework y extrae
    metadata = extract_metadata(response)
    if metadata:
        print(f"Tokens: {metadata.input_tokens} / {metadata.output_tokens}")

Extensibilidad:
    from telemetry.extractors import register_extractor, BaseExtractor
    
    class MyExtractor(BaseExtractor):
        # ...
    
    register_extractor(MyExtractor())
"""
from typing import Any, Optional, List

from telemetry.extractors.base import BaseExtractor, ResponseMetadata
from telemetry.extractors.foundry import FoundryExtractor
from telemetry.extractors.agent_framework import AgentFrameworkExtractor


# Registry de extractores ordenados por prioridad
# Primero = más específico, se evalúa antes
_EXTRACTORS: List[BaseExtractor] = [
    FoundryExtractor(),
    AgentFrameworkExtractor(),
]


def get_extractor(response: Any) -> Optional[BaseExtractor]:
    """
    Auto-detecta el extractor correcto para el response.
    
    Itera por los extractores registrados en orden de prioridad
    y retorna el primero que puede procesar el response.
    
    Args:
        response: Objeto de respuesta de cualquier framework
        
    Returns:
        Extractor compatible o None si no hay match
    """
    for extractor in _EXTRACTORS:
        try:
            if extractor.can_extract(response):
                return extractor
        except Exception:
            # Silenciar errores de detección
            continue
    return None


def extract_metadata(response: Any) -> Optional[ResponseMetadata]:
    """
    Extrae metadata normalizada del response.
    
    Detecta automáticamente el framework y extrae los datos
    en formato normalizado.
    
    Args:
        response: Objeto de respuesta de cualquier framework
        
    Returns:
        ResponseMetadata normalizada o None si no se reconoce
    
    Example:
        >>> response = openai.responses.create(...)
        >>> metadata = extract_metadata(response)
        >>> metadata.input_tokens
        500
    """
    extractor = get_extractor(response)
    if extractor is None:
        return None
    
    try:
        return extractor.extract(response)
    except Exception:
        # Silenciar errores de extracción
        return None


def register_extractor(extractor: BaseExtractor, priority: int = -1) -> None:
    """
    Registra un nuevo extractor.
    
    Args:
        extractor: Instancia del extractor
        priority: Posición en la lista (-1 = al final)
    
    Example:
        from telemetry.extractors import register_extractor, BaseExtractor
        
        class LangChainExtractor(BaseExtractor):
            # ...
        
        register_extractor(LangChainExtractor(), priority=0)  # Alta prioridad
    """
    if priority < 0:
        _EXTRACTORS.append(extractor)
    else:
        _EXTRACTORS.insert(priority, extractor)


def get_registered_extractors() -> List[BaseExtractor]:
    """Retorna lista de extractores registrados (para debug)."""
    return list(_EXTRACTORS)


__all__ = [
    # Base classes
    "BaseExtractor",
    "ResponseMetadata",
    # Extractores específicos
    "FoundryExtractor",
    "AgentFrameworkExtractor",
    # Funciones principales
    "get_extractor",
    "extract_metadata",
    "register_extractor",
    "get_registered_extractors",
]
