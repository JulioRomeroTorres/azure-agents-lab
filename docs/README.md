# Drafting Agent

Agente de Azure AI Foundry que genera documentos corporativos a partir de plantillas.

## Arquitectura

```
new-foundry/
├── mcp_server/          # Servidor MCP (expone el agente como herramientas)
├── services/            # Lógica de negocio (cliente del agente)
├── tools/               # Herramientas del agente (búsqueda, renderizado)
├── telemetry/           # Librería de telemetría OpenTelemetry
├── test_chainlit/       # UI de prueba con Chainlit
├── config.py            # Configuración centralizada
└── .env                 # Variables de entorno
```

## Quick Start

### 1. Configurar variables de entorno

Crear archivo `.env`:
```bash
# Azure Service Principal
AZURE_TENANT_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...

# Azure AI Foundry
ENDPOINT=https://your-project.services.ai.azure.com/api/projects/your-project
MODEL_DEPLOYMENT=gpt-4.1-mini
AGENT_NAME=drafting-agent

# Azure AI Search
AI_SEARCH_ENDPOINT=https://your-search.search.windows.net
AI_SEARCH_API_KEY=...
AI_SEARCH_INDEX=your-index

# MCP Server Security (opcional, default: true)
MCP_ALLOW_ALL_HOSTS=true
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Iniciar servidor MCP

```bash
python -m mcp_server.server
```

El servidor estará disponible en `http://localhost:8000/mcp`

### 4. (Opcional) Iniciar UI Chainlit

```bash
chainlit run test_chainlit/app.py --port 8001
```

## Deployment en Azure App Service

### Startup Command

```bash
python -m uvicorn mcp_server.server:app --host 0.0.0.0 --port 8000 --forwarded-allow-ips='*'
```

### Variables de entorno requeridas

Configura todas las variables del `.env` en App Service → Settings → Environment variables.

> **Importante:** Asegúrate de configurar `MCP_ALLOW_ALL_HOSTS=true` para permitir conexiones desde cualquier cliente.

### Verificar deployment

```bash
curl https://your-app.azurewebsites.net/health
# Respuesta: {"status":"healthy","service":"drafting-agent"}
```

## Uso

### Via MCP Client

```python
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# Local
url = "http://localhost:8000/mcp"
# Producción
url = "https://your-app.azurewebsites.net/mcp"

async with streamablehttp_client(url) as (read, write, _):
    async with ClientSession(read, write) as session:
        await session.initialize()
        
        # Enviar mensaje
        result = await session.call_tool(
            "send_message",
            {"message": "Necesito una plantilla de vacaciones"}
        )
```

## Documentación Adicional

- [Servidor MCP](mcp_server.md) - Herramientas, seguridad y deployment
- [Servicios](services.md) - AgentClient y ConversationManager
- [Herramientas](tools.md) - search_templates, render_template
- [Configuración](configuration.md) - Variables de entorno
- [Telemetría](../telemetry/README.md) - OpenTelemetry y Application Insights
