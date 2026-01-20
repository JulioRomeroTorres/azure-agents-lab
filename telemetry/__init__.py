"""
Paquete de telemetría para Foundry Agent Service.

Uso con decorators:
    from telemetry import trace_tool, trace_agent
    
    @trace_tool
    def my_tool(args):
        return result

Inicialización:
    from telemetry import auto_instrument
    auto_instrument("my-agent", local_export=True)
"""
from telemetry.core import AgentTracer, get_tracer, set_tracer
from telemetry.auto import auto_instrument
from telemetry.decorators import (
    trace_tool,
    trace_agent,
    trace_retrieval,
    trace_llm,
    trace_a2a,
    trace_workflow,
)
from telemetry.context import add_tokens, add_response_metadata, identity_context
from telemetry import attributes


def init_telemetry(
    service_name: str,
    exporter=None,
    service_version: str = "1.0.0",
) -> AgentTracer:
    """Inicializa telemetría manualmente."""
    tracer = AgentTracer(
        service_name=service_name,
        service_version=service_version,
        exporter=exporter,
    )
    set_tracer(tracer)
    return tracer


__all__ = [
    # Inicialización
    "auto_instrument",
    "init_telemetry",
    "get_tracer",
    "AgentTracer",
    # Decorators
    "trace_tool",
    "trace_agent",
    "trace_retrieval",
    "trace_llm",
    "trace_a2a",
    "trace_workflow",
    # Attributes
    "attributes",
]
