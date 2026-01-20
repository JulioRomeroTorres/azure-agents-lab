"""
Exporter para Azure Application Insights.

Exporta spans a Application Insights vía connection string.
Soporta autenticación Entra ID (AAD) con DefaultAzureCredential.
"""
from azure.identity import DefaultAzureCredential
from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter


def create_exporter(connection_string: str, use_credential: bool = True) -> AzureMonitorTraceExporter:
    """
    Crea exporter para Application Insights.
    
    Args:
        connection_string: Connection string de Application Insights.
        use_credential: Si True, usa DefaultAzureCredential para Entra ID auth.
        
    Returns:
        AzureMonitorTraceExporter configurado.
    """
    if use_credential:
        credential = DefaultAzureCredential()
        return AzureMonitorTraceExporter(
            connection_string=connection_string,
            credential=credential
        )
    else:
        return AzureMonitorTraceExporter(connection_string=connection_string)

