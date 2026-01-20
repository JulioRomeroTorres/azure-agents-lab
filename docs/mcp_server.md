# Servidor MCP

El agente se expone mediante el protocolo [Model Context Protocol (MCP)](https://modelcontextprotocol.io), permitiendo que cualquier cliente MCP compatible consuma sus capacidades.

## Ubicación

```
mcp_server/
├── __init__.py
└── server.py      # Definición del servidor y herramientas
```

## Herramientas Expuestas

### `send_message`

Envía un mensaje al agente y obtiene una respuesta.

**Parámetros:**
| Nombre | Tipo | Requerido | Descripción |
|--------|------|-----------|-------------|
| `message` | string | Sí | Mensaje del usuario |
| `conversation_id` | string | No | ID de conversación existente |

**Respuesta:**
```json
{
  "conversation_id": "conv_abc123...",
  "response": "Para generar la plantilla de vacaciones..."
}
```

### `create_conversation`

Crea una nueva conversación vacía.

**Parámetros:** Ninguno

**Respuesta:**
```json
{
  "conversation_id": "conv_xyz789..."
}
```

## Endpoints

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/mcp` | POST/GET/DELETE | Protocolo MCP streamable-http |
| `/health` | GET | Health check para Azure App Service |

## Seguridad: DNS Rebinding Protection

El servidor MCP incluye protección contra ataques DNS rebinding. Se configura mediante variables de entorno:

| Variable | Valor | Descripción |
|----------|-------|-------------|
| `MCP_ALLOW_ALL_HOSTS` | `true` | Desactiva protección (APIs públicas) |
| `MCP_ALLOW_ALL_HOSTS` | `false` | Activa modo restringido |
| `MCP_ALLOWED_HOSTS` | `*.azurewebsites.net:*,myapp.com:*` | Lista de hosts permitidos (modo restringido) |

**Por defecto:** `MCP_ALLOW_ALL_HOSTS=true` permite acceso global desde cualquier host.

## Ejecución

### Local (desarrollo)

```bash
python -m mcp_server.server
```

El servidor inicia en `http://localhost:8000/mcp` por defecto.

### Azure App Service (producción)

**Startup Command:**
```bash
python -m uvicorn mcp_server.server:app --host 0.0.0.0 --port 8000 --forwarded-allow-ips='*'
```

**Variables de entorno requeridas en App Service:**
- Todas las de Azure Service Principal
- Todas las de Azure AI Foundry
- `MCP_ALLOW_ALL_HOSTS=true` (para permitir acceso público)

### Configurar puerto (local)

```bash
FASTMCP_PORT=8080 python -m mcp_server.server
```

## Conectar Clientes

### Cliente Python (Chainlit)

```python
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_SERVER_URL = "https://your-app.azurewebsites.net/mcp"

async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
    async with ClientSession(read, write) as session:
        await session.initialize()
        result = await session.call_tool("send_message", {
            "message": "Hello",
            "conversation_id": "conv_123"
        })
```

### Claude Code

```bash
claude mcp add --transport http drafting-agent http://localhost:8000/mcp
```

### Configuración JSON

```json
{
  "mcpServers": {
    "drafting-agent": {
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

### MCP Inspector (pruebas)

```bash
npx @modelcontextprotocol/inspector
# Conectar a: http://localhost:8000/mcp
```

## Verificar Deployment

```bash
# Health check
curl https://your-app.azurewebsites.net/health

# Respuesta esperada:
{"status":"healthy","service":"drafting-agent"}
```
