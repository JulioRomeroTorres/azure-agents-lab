"""
Contexto de telemetría para captura de métricas del SDK.

Permite capturar cada llamada LLM como un span individual
y acumular totales para el span padre.
Thread-safe para manejo concurrente de requests.
"""
import json
import threading
from datetime import datetime, timezone
from contextlib import contextmanager
from typing import Optional, Any

from opentelemetry import trace

# Thread-local storage para contexto (thread-safe)
_local = threading.local()


def _get_context():
    """Obtiene el contexto de métricas actual."""
    if not hasattr(_local, 'ctx'):
        _local.ctx = None
    return _local.ctx


def _set_context(ctx):
    """Establece el contexto de métricas."""
    _local.ctx = ctx


@contextmanager
def metrics_context():
    """
    Context manager para tracking de métricas.
    
    Uso interno en @trace_agent.
    """
    ctx = {
        'input_tokens': 0,
        'output_tokens': 0,
        'cached_tokens': 0,
        'reasoning_tokens': 0,
        'response_ids': [],
        'llm_call_count': 0,
    }
    _set_context(ctx)
    try:
        yield ctx
    finally:
        _set_context(None)


def add_tokens(input_tokens: int = 0, output_tokens: int = 0):
    """Agrega tokens al contexto actual."""
    ctx = _get_context()
    if ctx is not None:
        ctx['input_tokens'] += input_tokens or 0
        ctx['output_tokens'] += output_tokens or 0


def add_response_metadata(response: Any):
    """
    Captura metadatos de la respuesta del SDK.
    
    Detecta automáticamente el framework (Foundry, MAF, etc) y extrae
    la metadata en formato normalizado.
    
    Crea un span hijo gen_ai.llm.response para cada llamada.
    Acumula totales en el contexto padre.
    
    Args:
        response: Objeto de respuesta de cualquier framework soportado
    """
    # Importar aquí para evitar circular import
    from telemetry.extractors import extract_metadata
    
    # Extraer metadata usando el extractor apropiado
    metadata = extract_metadata(response)
    if metadata is None:
        return  # Framework no soportado - no-op silencioso
    
    ctx = _get_context()
    tracer = trace.get_tracer(__name__)
    
    # Crear span para esta llamada LLM
    span_name = "gen_ai.llm.response"
    with tracer.start_as_current_span(span_name) as span:
        # Propagar identidad
        identity = _get_identity()
        if identity:
            for key, value in identity.items():
                span.set_attribute(key, value)
        
        ts = datetime.now(timezone.utc).isoformat()
        
        # Atributos básicos
        span.set_attribute("gen_ai.response.type", metadata.response_type)
        if metadata.response_id:
            span.set_attribute("gen_ai.response.id", metadata.response_id)
        
        if metadata.function_calls:
            span.set_attribute("gen_ai.response.function_calls", json.dumps(metadata.function_calls))
        
        # Tokens de esta llamada específica
        span.set_attribute("gen_ai.usage.input_tokens", metadata.input_tokens)
        span.set_attribute("gen_ai.usage.output_tokens", metadata.output_tokens)
        span.set_attribute("gen_ai.usage.total_tokens", metadata.total_tokens)
        
        if metadata.cached_tokens > 0:
            span.set_attribute("gen_ai.usage.cached_tokens", metadata.cached_tokens)
        
        if metadata.reasoning_tokens > 0:
            span.set_attribute("gen_ai.usage.reasoning_tokens", metadata.reasoning_tokens)
        
        if metadata.model_id:
            span.set_attribute("gen_ai.request.model", metadata.model_id)
        
        span.set_attribute("timestamp", ts)
    
    # Acumular en contexto padre
    if ctx is not None:
        ctx['input_tokens'] += metadata.input_tokens
        ctx['output_tokens'] += metadata.output_tokens
        ctx['cached_tokens'] += metadata.cached_tokens
        ctx['reasoning_tokens'] += metadata.reasoning_tokens
        ctx['llm_call_count'] += 1
        
        if metadata.response_id:
            ctx['response_ids'].append(metadata.response_id)


def get_accumulated_metrics() -> Optional[dict]:
    """Obtiene métricas acumuladas."""
    return _get_context()


# Aliases para compatibilidad
token_tracking = metrics_context
get_accumulated_tokens = get_accumulated_metrics


# ========================================
# Identity Context - Propagación de identidad
# ========================================

def _get_identity():
    """Obtiene la identidad actual del thread."""
    if not hasattr(_local, 'identity'):
        _local.identity = None
    return _local.identity


def _set_identity(identity):
    """Establece la identidad en el thread."""
    _local.identity = identity


@contextmanager
def identity_context(
    enduser_id: str = None,
    service_name: str = None,
    project_solution: str = None,
    biz_unit: str = None,
    biz_domain: str = None,
    biz_subdomain: str = None,
):
    """
    Context manager para propagar identidad a todos los spans.
    
    Args:
        enduser_id: Usuario persona (email, ID)
        service_name: Aplicación que consume el agente
        project_solution: Nombre de la solución madre
        biz_unit: Unidad de negocio / centro de costos
        biz_domain: Dominio lógico
        biz_subdomain: Subdominio
    """
    identity = {
        'enduser.id': enduser_id,
        'service.name': service_name,
        'project.solution.name': project_solution,
        'biz.unit': biz_unit,
        'biz.domain': biz_domain,
        'biz.subdomain': biz_subdomain,
    }
    # Filtrar None
    identity = {k: v for k, v in identity.items() if v is not None}
    
    _set_identity(identity)
    try:
        yield identity
    finally:
        _set_identity(None)


def apply_identity_to_span(span):
    """
    Aplica los atributos de identidad al span actual.
    
    Llamar dentro de un identity_context para propagar.
    """
    identity = _get_identity()
    if identity and span:
        for key, value in identity.items():
            span.set_attribute(key, value)


def get_current_identity() -> Optional[dict]:
    """Obtiene la identidad actual (para debug/logging)."""
    return _get_identity()
