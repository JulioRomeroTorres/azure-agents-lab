"""
Decorators para telemetría de Foundry Agent Service.

Uso:
    @trace_tool
    def my_tool(args):
        return result
    
    @trace_agent
    def handle_request(conversation_id, message):
        return response
"""
import functools
import json
import time
from datetime import datetime, timezone
from typing import Callable

from telemetry.core import get_tracer
from telemetry import attributes as attr
from telemetry.context import apply_identity_to_span


def trace_tool(func: Callable) -> Callable:
    """
    Instrumenta un tool automáticamente.
    
    Captura: nombre, argumentos, resultado, duración.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        tracer = get_tracer()
        
        if not tracer:
            return func(*args, **kwargs)
        
        tool_name = func.__name__
        arguments = json.dumps(kwargs, default=str, ensure_ascii=False)
        
        with tracer.tool_span(tool_name, arguments=arguments) as span:
            # Propagar identidad al span
            apply_identity_to_span(span)
            
            result = func(*args, **kwargs)
            
            if isinstance(result, str):
                span.set_attribute(attr.TOOL_RESULT, result)
            elif result is not None:
                span.set_attribute(attr.TOOL_RESULT, str(result))
            
            return result
    
    return wrapper


def trace_agent(
    agent_name: str = None,
    model: str = None,
):
    """
    Instrumenta una función que procesa requests de agente.
    
    Captura: conversation_id, user_input, response, tokens, duración.
    
    Soporta tanto funciones como métodos de clase.
    Para métodos: def method(self, conversation_id, message)
    Para funciones: def func(conversation_id, message)
    
    Tokens se capturan automáticamente si se llama add_tokens()
    en el código que procesa response.usage.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            
            # Detectar si es método de clase (primer arg es self)
            if args and hasattr(args[0], '__class__') and not isinstance(args[0], str):
                conversation_id = args[1] if len(args) > 1 else kwargs.get('conversation_id')
                message = args[2] if len(args) > 2 else kwargs.get('message')
            else:
                conversation_id = args[0] if args else kwargs.get('conversation_id')
                message = args[1] if len(args) > 1 else kwargs.get('message')
            
            if not tracer:
                return func(*args, **kwargs)
            
            # Importar aquí para evitar circular import
            from telemetry.context import metrics_context, get_accumulated_metrics
            
            with tracer.agent_span(
                conversation_id=str(conversation_id) if conversation_id else "unknown",
                agent_name=agent_name or func.__name__,
                model=model,
                user_input=str(message) if message else "",
            ) as span:
                # Propagar identidad al span del agente
                apply_identity_to_span(span)
                
                # Iniciar tracking de métricas
                with metrics_context():
                    result = func(*args, **kwargs)
                    
                    # Capturar métricas acumuladas
                    metrics = get_accumulated_metrics()
                    if metrics:
                        if metrics.get('input_tokens', 0) > 0:
                            span.set_attribute(attr.USAGE_INPUT_TOKENS, metrics['input_tokens'])
                            span.set_attribute(attr.USAGE_OUTPUT_TOKENS, metrics['output_tokens'])
                            span.set_attribute(attr.USAGE_TOTAL_TOKENS, 
                                metrics['input_tokens'] + metrics['output_tokens'])
                        
                        if metrics.get('cached_tokens', 0) > 0:
                            span.set_attribute(attr.USAGE_CACHED_TOKENS, metrics['cached_tokens'])
                        
                        if metrics.get('reasoning_tokens', 0) > 0:
                            span.set_attribute(attr.USAGE_REASONING_TOKENS, metrics['reasoning_tokens'])
                    
                    tracer.set_response(span, result if isinstance(result, str) else str(result))
                    return result
        
        return wrapper
    return decorator


def trace_retrieval(source: str):
    """
    Instrumenta funciones de búsqueda/RAG.
    
    Captura: source, query, doc_ids, duración.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            
            if not tracer:
                return func(*args, **kwargs)
            
            query = kwargs.get("query", args[0] if args else None)
            top_k = kwargs.get("top", kwargs.get("top_k"))
            
            with tracer.retrieval_span(source, query=str(query), top_k=top_k) as span:
                # Propagar identidad
                apply_identity_to_span(span)
                
                result = func(*args, **kwargs)
                
                if isinstance(result, list):
                    doc_ids = [r.get("doc_id") for r in result if isinstance(r, dict)]
                    if doc_ids:
                        span.set_attribute(attr.RETRIEVAL_DOC_IDS, json.dumps(doc_ids))
                
                return result
        
        return wrapper
    return decorator


def trace_llm(model: str = None):
    """
    Instrumenta llamadas a LLM.
    
    Captura: model, tokens, duración.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            
            if not tracer:
                return func(*args, **kwargs)
            
            with tracer.llm_span(model=model) as span:
                result = func(*args, **kwargs)
                
                # Extraer tokens si el resultado tiene usage
                if hasattr(result, "usage") and result.usage:
                    tracer.set_token_usage(
                        span,
                        result.usage.input_tokens or 0,
                        result.usage.output_tokens or 0,
                    )
                
                return result
        
        return wrapper
    return decorator


def trace_a2a(parent_agent: str = None):
    """
    Instrumenta llamadas Agent-to-Agent.
    
    Captura: parent, child, workflow info.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            
            if not tracer:
                return func(*args, **kwargs)
            
            child_agent = kwargs.get("agent_name", func.__name__)
            
            with tracer._tracer.start_as_current_span(attr.SPAN_AGENT_DELEGATE) as span:
                start_ts = datetime.now(timezone.utc).isoformat()
                span.set_attribute(attr.TIMESTAMP_START, start_ts)
                
                if parent_agent:
                    span.set_attribute(attr.AGENT_PARENT, parent_agent)
                span.set_attribute(attr.AGENT_CHILD, child_agent)
                
                start_time = time.time()
                result = func(*args, **kwargs)
                
                span.set_attribute(attr.TIMESTAMP_END, datetime.now(timezone.utc).isoformat())
                span.set_attribute(attr.DURATION_MS, (time.time() - start_time) * 1000)
                
                return result
        
        return wrapper
    return decorator


def trace_workflow(workflow_name: str):
    """
    Instrumenta pasos de un workflow.
    
    Captura: workflow name, step, duración.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, step: int = None, **kwargs):
            tracer = get_tracer()
            
            if not tracer:
                return func(*args, step=step, **kwargs)
            
            with tracer._tracer.start_as_current_span("gen_ai.workflow.step") as span:
                start_ts = datetime.now(timezone.utc).isoformat()
                span.set_attribute(attr.TIMESTAMP_START, start_ts)
                span.set_attribute(attr.WORKFLOW_NAME, workflow_name)
                
                if step is not None:
                    span.set_attribute(attr.WORKFLOW_STEP, step)
                
                start_time = time.time()
                result = func(*args, step=step, **kwargs)
                
                span.set_attribute(attr.TIMESTAMP_END, datetime.now(timezone.utc).isoformat())
                span.set_attribute(attr.DURATION_MS, (time.time() - start_time) * 1000)
                
                return result
        
        return wrapper
    return decorator
