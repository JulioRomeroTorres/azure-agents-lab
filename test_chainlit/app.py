"""
Chainlit UI para el Drafting Agent.
Conecta con el servidor MCP del agente.
"""
import asyncio
import json
import chainlit as cl
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# Configuración del servidor MCP
# MCP_SERVER_URL = "http://localhost:8000/mcp"
MCP_SERVER_URL = "https://appsaiaseu2d02-b4hshxbccfgqgve9.eastus2-01.azurewebsites.net/mcp"


@cl.on_chat_start
async def on_chat_start():
    """Inicializa la conexión y crea una conversación."""
    try:
        async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Crear conversación llamando al tool
                result = await session.call_tool("create_conversation", {})
                
                # Extraer conversation_id del resultado
                if result.content and len(result.content) > 0:
                    content = result.content[0]
                    if hasattr(content, 'text'):
                        data = json.loads(content.text)
                        conversation_id = data.get("conversation_id")
                        cl.user_session.set("conversation_id", conversation_id)
                
                await cl.Message(
                    content="🤖 **Drafting Agent**\n\n"
                            "Conversación iniciada.\n"
                            "Puedo ayudarte a generar plantillas de documentos corporativos.\n\n"
                            "_Ejemplos: solicitud de vacaciones, carta de renuncia..._"
                ).send()
                
    except Exception as e:
        await cl.Message(
            content=f"❌ **Error:** No se puede conectar con el servidor MCP.\n\n"
                    f"Asegúrate de que el servidor esté corriendo:\n"
                    f"```bash\npython -m mcp_server.server\n```\n\n"
                    f"Detalle: {e}"
        ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Envía mensaje al agente via MCP y muestra la respuesta."""
    conversation_id = cl.user_session.get("conversation_id")
    
    if not conversation_id:
        await cl.Message(content="❌ No hay conversación activa. Recarga la página.").send()
        return
    
    try:
        async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Llamar al tool send_message
                result = await session.call_tool(
                    "send_message",
                    {
                        "message": message.content,
                        "conversation_id": conversation_id,
                    }
                )
                
                # Extraer respuesta
                if result.content and len(result.content) > 0:
                    content = result.content[0]
                    if hasattr(content, 'text'):
                        data = json.loads(content.text)
                        await cl.Message(content=data.get("response", "Sin respuesta")).send()
                        return
                
                await cl.Message(content="❌ Respuesta vacía del agente.").send()
                
    except Exception as e:
        await cl.Message(content=f"❌ Error: {e}").send()
