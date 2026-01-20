# Configuración

Todas las variables se centralizan en `config.py` y se cargan desde el archivo `.env`.

## Variables de Entorno

### Azure Service Principal

```bash
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id
AZURE_CLIENT_SECRET=your-client-secret
```

Credenciales para autenticación con Azure usando `DefaultAzureCredential`.

### Azure AI Foundry

```bash
ENDPOINT=https://your-project.services.ai.azure.com/api/projects/your-project
MODEL_DEPLOYMENT=gpt-4.1-mini
AGENT_NAME=drafting-agent
```

| Variable | Descripción |
|----------|-------------|
| `ENDPOINT` | URL completa del proyecto Foundry |
| `MODEL_DEPLOYMENT` | Nombre del deployment del modelo |
| `AGENT_NAME` | Nombre del agente en Foundry |

### Azure AI Search

```bash
AI_SEARCH_ENDPOINT=https://your-search.search.windows.net
AI_SEARCH_API_KEY=your-api-key
AI_SEARCH_INDEX=your-index-name
```

| Variable | Descripción |
|----------|-------------|
| `AI_SEARCH_ENDPOINT` | URL del servicio Azure AI Search |
| `AI_SEARCH_API_KEY` | API Key del servicio |
| `AI_SEARCH_INDEX` | Nombre del índice de plantillas |

### Telemetría

```bash
TELEMETRY_MODE=local  # local | cloud | disabled
TELEMETRY_SERVICE_NAME=drafting-agent
TELEMETRY_SERVICE_VERSION=1.0.0
APPINSIGHTS_CONNECTION_STRING=...  # Solo para mode=cloud
```

| Variable | Descripción |
|----------|-------------|
| `TELEMETRY_MODE` | `local` (consola), `cloud` (App Insights), `disabled` |
| `TELEMETRY_SERVICE_NAME` | Nombre del servicio en telemetría |
| `TELEMETRY_SERVICE_VERSION` | Versión del servicio |
| `APPINSIGHTS_CONNECTION_STRING` | Connection string de Application Insights |

### MCP Server Security

```bash
MCP_ALLOW_ALL_HOSTS=true   # true | false
MCP_ALLOWED_HOSTS=         # hosts separados por coma (solo si ALLOW_ALL=false)
```

| Variable | Descripción |
|----------|-------------|
| `MCP_ALLOW_ALL_HOSTS` | `true` desactiva protección DNS rebinding (acceso global) |
| `MCP_ALLOWED_HOSTS` | Lista de hosts permitidos: `*.azurewebsites.net:*,myapp.com:*` |

> **Nota:** Por defecto `MCP_ALLOW_ALL_HOSTS=true` permite que el servidor sea accesible desde cualquier dominio, necesario para APIs públicas y Azure App Service.

## Archivo .env

Ejemplo completo:

```bash
# Azure Service Principal
AZURE_TENANT_ID=a3d68769-d0a8-43cd-8e39-a05d349e8c80
AZURE_CLIENT_ID=9c5f559e-a8c6-4e7d-ae13-a3cac5c112d6
AZURE_CLIENT_SECRET=your-secret

# Azure AI Foundry
ENDPOINT=https://proj-datacraft-02-resource.services.ai.azure.com/api/projects/proj-datacraft-02
MODEL_DEPLOYMENT=gpt-4.1-mini
AGENT_NAME=drafting-agent

# Azure AI Search
AI_SEARCH_ENDPOINT=https://aaisdatacraft01.search.windows.net
AI_SEARCH_API_KEY=your-api-key
AI_SEARCH_INDEX=obj-acdb-draft

# Telemetría
TELEMETRY_MODE=cloud
TELEMETRY_SERVICE_NAME=drafting-agent
TELEMETRY_SERVICE_VERSION=1.0.0
APPINSIGHTS_CONNECTION_STRING=InstrumentationKey=...

# MCP Server Security
MCP_ALLOW_ALL_HOSTS=true
MCP_ALLOWED_HOSTS=
```

## Uso en Código

```python
import config

# Usar las variables
endpoint = config.ENDPOINT
agent_name = config.AGENT_NAME
allow_all = config.MCP_ALLOW_ALL_HOSTS
```

## Azure App Service

Para deployment en Azure App Service, configura las mismas variables en **Settings → Environment variables**.

Variables críticas para App Service:
- `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`
- `ENDPOINT`, `MODEL_DEPLOYMENT`, `AGENT_NAME`
- `AI_SEARCH_ENDPOINT`, `AI_SEARCH_API_KEY`, `AI_SEARCH_INDEX`
- `MCP_ALLOW_ALL_HOSTS=true`
