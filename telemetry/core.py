"""
Core de telemetría para Foundry Agent Service.

Proporciona AgentTracer para instrumentar agentes con OpenTelemetry.
"""
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import Status, StatusCode, Span

from telemetry import attributes as attr


class AgentTracer:
    """
    Tracer reutilizable para instrumentar agentes de Foundry.
    
    Soporta cualquier exporter (local, Application Insights, etc).
    """
    
    def __init__(
        self,
        service_name: str,
        service_version: str = "1.0.0",
        exporter=None,
    ):
        """
        Inicializa el tracer.
        
        Args:
            service_name: Nombre del servicio/agente.
            service_version: Versión del servicio.
            exporter: SpanExporter de OpenTelemetry.
        """
        self.service_name = service_name
        self.service_version = service_version
        
        # Configurar Resource
        resource = Resource.create({
            "service.name": service_name,
            "service.version": service_version,
        })
        
        # Configurar Provider
        self._provider = TracerProvider(resource=resource)
        
        if exporter:
            from opentelemetry.sdk.trace.export import BatchSpanProcessor
            self._provider.add_span_processor(BatchSpanProcessor(exporter))
        
        trace.set_tracer_provider(self._provider)
        self._tracer = trace.get_tracer(service_name, service_version)
    
    @contextmanager
    def agent_span(
        self,
        conversation_id: str,
        agent_name: str = None,
        model: str = None,
        user_input: str = None,
    ):
        """
        Crea span raíz para invocación de agente.
        
        Usage:
            with tracer.agent_span(conv_id, "my-agent") as span:
                # ... lógica del agente
                span.set_attribute(attr.RESPONSE_CONTENT, response)
        """
        start_time = time.time()
        start_ts = datetime.now(timezone.utc).isoformat()
        
        with self._tracer.start_as_current_span(attr.SPAN_AGENT_INVOKE) as span:
            span.set_attribute(attr.CONVERSATION_ID, conversation_id)
            span.set_attribute(attr.TIMESTAMP_START, start_ts)
            
            if agent_name:
                span.set_attribute(attr.AGENT_NAME, agent_name)
            if model:
                span.set_attribute(attr.REQUEST_MODEL, model)
            if user_input:
                span.set_attribute(attr.USER_INPUT, user_input)
            
            try:
                yield span
                span.set_status(Status(StatusCode.OK))
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute(attr.ERROR, True)
                span.set_attribute(attr.ERROR_TYPE, type(e).__name__)
                span.set_attribute(attr.ERROR_MESSAGE, str(e))
                raise
            finally:
                end_time = time.time()
                span.set_attribute(attr.TIMESTAMP_END, datetime.now(timezone.utc).isoformat())
                span.set_attribute(attr.DURATION_MS, (end_time - start_time) * 1000)
    
    @contextmanager
    def tool_span(
        self,
        tool_name: str,
        call_id: str = None,
        arguments: str = None,
    ):
        """
        Crea child span para llamada a tool.
        """
        start_time = time.time()
        start_ts = datetime.now(timezone.utc).isoformat()
        
        with self._tracer.start_as_current_span(attr.SPAN_TOOL_CALL) as span:
            span.set_attribute(attr.TOOL_NAME, tool_name)
            span.set_attribute(attr.TIMESTAMP_START, start_ts)
            
            if call_id:
                span.set_attribute(attr.TOOL_CALL_ID, call_id)
            if arguments:
                span.set_attribute(attr.TOOL_ARGUMENTS, arguments[:1000])
            
            try:
                yield span
                span.set_status(Status(StatusCode.OK))
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute(attr.TOOL_ERROR, str(e))
                raise
            finally:
                end_time = time.time()
                span.set_attribute(attr.TIMESTAMP_END, datetime.now(timezone.utc).isoformat())
                span.set_attribute(attr.DURATION_MS, (end_time - start_time) * 1000)
    
    @contextmanager
    def llm_span(
        self,
        model: str = None,
    ):
        """
        Crea child span para llamada a LLM.
        """
        start_time = time.time()
        start_ts = datetime.now(timezone.utc).isoformat()
        
        with self._tracer.start_as_current_span(attr.SPAN_LLM_CALL) as span:
            span.set_attribute(attr.TIMESTAMP_START, start_ts)
            
            if model:
                span.set_attribute(attr.REQUEST_MODEL, model)
            
            try:
                yield span
                span.set_status(Status(StatusCode.OK))
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
            finally:
                end_time = time.time()
                span.set_attribute(attr.TIMESTAMP_END, datetime.now(timezone.utc).isoformat())
                span.set_attribute(attr.DURATION_MS, (end_time - start_time) * 1000)
    
    @contextmanager
    def retrieval_span(
        self,
        source: str,
        query: str = None,
        top_k: int = None,
    ):
        """
        Crea child span para retrieval/RAG.
        """
        start_time = time.time()
        start_ts = datetime.now(timezone.utc).isoformat()
        
        with self._tracer.start_as_current_span(attr.SPAN_RETRIEVAL) as span:
            span.set_attribute(attr.RETRIEVAL_SOURCE, source)
            span.set_attribute(attr.TIMESTAMP_START, start_ts)
            
            if query:
                span.set_attribute(attr.RETRIEVAL_QUERY, query)
            if top_k:
                span.set_attribute(attr.RETRIEVAL_TOP_K, top_k)
            
            try:
                yield span
                span.set_status(Status(StatusCode.OK))
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
            finally:
                end_time = time.time()
                span.set_attribute(attr.TIMESTAMP_END, datetime.now(timezone.utc).isoformat())
                span.set_attribute(attr.DURATION_MS, (end_time - start_time) * 1000)
    
    def set_token_usage(self, span: Span, input_tokens: int, output_tokens: int):
        """Agrega métricas de tokens a un span."""
        span.set_attribute(attr.USAGE_INPUT_TOKENS, input_tokens)
        span.set_attribute(attr.USAGE_OUTPUT_TOKENS, output_tokens)
        span.set_attribute(attr.USAGE_TOTAL_TOKENS, input_tokens + output_tokens)
    
    def set_response(self, span: Span, content: str, finish_reason: str = None):
        """Agrega respuesta del agente al span."""
        span.set_attribute(attr.RESPONSE_CONTENT, content[:2000] if content else "")
        if finish_reason:
            span.set_attribute(attr.RESPONSE_FINISH_REASON, finish_reason)
    
    def shutdown(self):
        """Cierra el tracer y exporta spans pendientes."""
        self._provider.shutdown()


# Singleton global (se inicializa con init_telemetry)
_tracer: Optional[AgentTracer] = None


def get_tracer() -> Optional[AgentTracer]:
    """Obtiene el tracer global."""
    return _tracer


def set_tracer(tracer: AgentTracer):
    """Establece el tracer global."""
    global _tracer
    _tracer = tracer
