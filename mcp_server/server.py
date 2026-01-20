"""
MCP Tool Server for Drafting Agent.

Expone el agente de Foundry como herramientas MCP para ser consumidas
por cualquier cliente compatible con el protocolo MCP.
"""
from datetime import datetime
from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse

import config
from services import AgentClient, ConversationManager

# Crear servidor MCP con configuración de seguridad
from mcp.server.streamable_http import TransportSecuritySettings

# Permitir cualquier host para acceso global
# En producción puedes restringir con MCP_ALLOWED_HOSTS=tu-dominio.com:*
if config.MCP_ALLOW_ALL_HOSTS.lower() == "true":
    # Desactivar protección DNS rebinding para APIs públicas
    security_settings = TransportSecuritySettings(enable_dns_rebinding_protection=False)
else:
    # Modo restringido: solo hosts específicos
    default_hosts = ["localhost:*", "127.0.0.1:*"]
    extra_hosts = config.MCP_ALLOWED_HOSTS.split(",")
    allowed_hosts = default_hosts + [h.strip() for h in extra_hosts if h.strip()]
    security_settings = TransportSecuritySettings(allowed_hosts=allowed_hosts)

mcp = FastMCP(config.AGENT_NAME, transport_security=security_settings)


# Health check endpoint para Azure App Service
@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    """Health check endpoint para monitoreo."""
    return JSONResponse({"status": "healthy", "service": config.AGENT_NAME})


# Instancias singleton
_agent_client = None
_conv_manager = None


def get_agent_client() -> AgentClient:
    global _agent_client
    if _agent_client is None:
        _agent_client = AgentClient()
    return _agent_client


def get_conversation_manager() -> ConversationManager:
    global _conv_manager
    if _conv_manager is None:
        _conv_manager = ConversationManager()
    return _conv_manager


@mcp.tool()
def send_message(message: str, conversation_id: str = None) -> dict:
    """
    Envía un mensaje al agente de drafting y obtiene una respuesta.
    
    El agente genera documentos corporativos a partir de plantillas.
    Puede buscar plantillas, solicitar datos faltantes y renderizar
    el documento final.
    
    Args:
        message: Mensaje del usuario describiendo el documento que necesita
        conversation_id: ID de conversación existente para mantener contexto.
                        Si no se proporciona, se crea una nueva conversación.
    
    Returns:
        dict con:
        - conversation_id: ID para continuar la conversación
        - response: Respuesta del agente
    """
    client = get_agent_client()
    manager = get_conversation_manager()
    
    # Crear conversación si no existe
    if not conversation_id:
        conversation_id = manager.create()
    
    response = client.send(conversation_id, message)
    
    return {
        "conversation_id": conversation_id,
        "response": response
    }


@mcp.tool()
def create_conversation() -> dict:
    """
    Crea una nueva conversación vacía con el agente.

    Útil para inicializar una sesión antes de enviar mensajes.

    Returns:
        dict con:
        - conversation_id: ID de la nueva conversación
    """
    manager = get_conversation_manager()
    conversation_id = manager.create()

    return {"conversation_id": conversation_id}


@mcp.tool()
def get_current_time() -> dict:
    """
    Obtiene la hora actual del sistema.

    Returns:
        dict con:
        - timestamp: Timestamp en formato ISO 8601
        - readable: Hora en formato legible
    """
    now = datetime.now()

    return {
        "timestamp": now.isoformat(),
        "readable": now.strftime("%Y-%m-%d %H:%M:%S")
    }


# Exponer app ASGI para producción (uvicorn/gunicorn)
app = mcp.streamable_http_app()


if __name__ == "__main__":
    # Ejecutar como servidor HTTP en desarrollo
    mcp.run(transport="streamable-http")
