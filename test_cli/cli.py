"""
CLI para interactuar con el Drafting Agent via MCP.

Uso:
    python cli.py              # Conecta a localhost:8000
    python cli.py --remote     # Conecta a Azure App Service
    python cli.py --url URL    # Conecta a URL personalizada
"""
import argparse
import asyncio
import json
import sys
import traceback

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


# URLs configuradas
LOCAL_URL = "http://127.0.0.1:8000/mcp"
REMOTE_URL = "https://appsaiaseu2d02-b4hshxbccfgqgve9.eastus2-01.azurewebsites.net/mcp"


def parse_args():
    """Parsea argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        description="CLI para el Drafting Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python cli.py              # Conecta a localhost:8000
  python cli.py --remote     # Conecta a Azure App Service
  python cli.py --url http://mi-server.com/mcp
  python cli.py --debug      # Muestra detalles completos de errores
        """
    )
    parser.add_argument(
        "--remote", "-r",
        action="store_true",
        help="Conectar a Azure App Service en lugar de localhost"
    )
    parser.add_argument(
        "--url", "-u",
        type=str,
        help="URL personalizada del servidor MCP"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Mostrar detalles completos de errores"
    )
    return parser.parse_args()


def extract_real_error(e: Exception) -> str:
    """Extrae el error real de excepciones anidadas de asyncio."""
    error_msg = str(e)
    
    if hasattr(e, 'exceptions'):
        real_errors = []
        for sub_e in e.exceptions:
            sub_msg = extract_real_error(sub_e) if hasattr(sub_e, 'exceptions') else str(sub_e)
            real_errors.append(f"  - {type(sub_e).__name__}: {sub_msg}")
        if real_errors:
            return f"{error_msg}\nSub-excepciones:\n" + "\n".join(real_errors)
    
    if e.__cause__:
        return f"{error_msg} -> Causado por: {type(e.__cause__).__name__}: {e.__cause__}"
    
    return error_msg


async def create_conversation(url: str, debug: bool = False) -> str:
    """Crea una nueva conversación y retorna el ID."""
    try:
        async with streamablehttp_client(url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool("create_conversation", {})
                
                if result.content and len(result.content) > 0:
                    content = result.content[0]
                    if hasattr(content, 'text'):
                        if "Error" in content.text:
                            raise Exception(f"Server error: {content.text}")
                        data = json.loads(content.text)
                        return data.get("conversation_id")
        return None
    except Exception as e:
        if debug:
            traceback.print_exc()
        raise


async def send_message(url: str, message: str, conversation_id: str, debug: bool = False) -> str:
    """Envía un mensaje al agente y retorna la respuesta."""
    try:
        async with streamablehttp_client(url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    "send_message",
                    {
                        "message": message,
                        "conversation_id": conversation_id,
                    }
                )
                
                if result.content and len(result.content) > 0:
                    content = result.content[0]
                    if hasattr(content, 'text'):
                        data = json.loads(content.text)
                        return data.get("response", "Sin respuesta")
        return "Error: respuesta vacía"
    except Exception as e:
        if debug:
            traceback.print_exc()
        raise


def print_header(url: str):
    """Imprime el header del CLI."""
    print("\n" + "=" * 60)
    print("  🤖 Drafting Agent CLI")
    print("=" * 60)
    print(f"  Servidor: {url}")
    print("-" * 60)
    print("  Comandos:")
    print("    /quit, /exit  - Salir")
    print("    /new          - Nueva conversación")
    print("    /clear        - Limpiar pantalla")
    print("-" * 60)
    print()


async def main():
    """Punto de entrada principal."""
    args = parse_args()
    
    # Determinar URL
    if args.url:
        url = args.url
    elif args.remote:
        url = REMOTE_URL
    else:
        url = LOCAL_URL
    
    print_header(url)
    
    # Crear conversación inicial
    print("Conectando al servidor...")
    try:
        conversation_id = await create_conversation(url, args.debug)
        if not conversation_id:
            print("❌ Error: No se pudo crear la conversación")
            sys.exit(1)
        print(f"✅ Conversación creada: {conversation_id[:20]}...")
        print()
    except Exception as e:
        error_detail = extract_real_error(e)
        print(f"❌ Error de conexión: {error_detail}")
        
        if args.debug:
            print("\n--- Stack trace completo ---")
            traceback.print_exc()
            print("----------------------------")
        
        print("\nSugerencias:")
        print("  1. Asegúrate de que el servidor esté corriendo:")
        print("     python -m mcp_server.server")
        print("  2. Para ver más detalles del error:")
        print("     python cli.py --debug")
        sys.exit(1)
    
    # Loop de interacción
    while True:
        try:
            user_input = input("👤 Tú: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ("/quit", "/exit", "/q"):
                print("\n👋 ¡Hasta luego!")
                break
            
            if user_input.lower() == "/new":
                print("Creando nueva conversación...")
                conversation_id = await create_conversation(url, args.debug)
                print(f"✅ Nueva conversación: {conversation_id[:20]}...")
                continue
            
            if user_input.lower() == "/clear":
                print("\033[2J\033[H")
                print_header(url)
                continue
            
            print("🤖 Agente: ", end="", flush=True)
            response = await send_message(url, user_input, conversation_id, args.debug)
            print(response)
            print()
            
        except KeyboardInterrupt:
            print("\n\n👋 ¡Hasta luego!")
            break
        except Exception as e:
            error_detail = extract_real_error(e)
            print(f"\n❌ Error: {error_detail}")
            if args.debug:
                traceback.print_exc()
            print()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(main())
