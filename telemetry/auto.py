"""
Auto-instrumentación para Foundry Agent Service.
"""
from typing import Optional

from telemetry.core import AgentTracer, set_tracer


def auto_instrument(
    service_name: str,
    connection_string: Optional[str] = None,
    local_export: bool = False,
    service_version: str = "1.0.0",
):
    """
    Inicializa telemetría de forma simple.
    
    Args:
        service_name: Nombre del servicio.
        connection_string: Connection string de App Insights.
        local_export: Si True, exporta a archivos locales.
        service_version: Versión del servicio.
    
    Usage:
        auto_instrument("my-agent", local_export=True)
        auto_instrument("my-agent", connection_string="...")
    """
    if connection_string:
        from telemetry.exporters.appinsights import create_exporter
        exporter = create_exporter(connection_string)
    elif local_export:
        from telemetry.exporters.local import create_exporter
        exporter = create_exporter()
    else:
        exporter = None
    
    tracer = AgentTracer(
        service_name=service_name,
        service_version=service_version,
        exporter=exporter,
    )
    set_tracer(tracer)
    return tracer
