# Cliente Chainlit para MCP Server

Cliente de ejemplo que conecta con el servidor MCP usando Chainlit como interfaz.

## Arquitectura

```
┌─────────────────────────────────┐
│  Chainlit UI (localhost:8001)   │
│  test_chainlit/app.py           │
└───────────────┬─────────────────┘
                │ HTTP (MCP Protocol)
                ▼
┌─────────────────────────────────┐
│  MCP Server (localhost:8000)    │  ← Local
│  O Azure App Service            │  ← Producción
└─────────────────────────────────┘
```

## Configuración

Edita `app.py` para apuntar al servidor correcto:

```python
# Local
MCP_SERVER_URL = "http://localhost:8000/mcp"

# Producción (Azure App Service)
MCP_SERVER_URL = "https://your-app.azurewebsites.net/mcp"
```

## Ejecución

### Opción 1: Local (servidor local)

**Terminal 1 - Backend MCP (desde raíz del proyecto):**
```bash
source .venv/bin/activate
python -m mcp_server.server
```

**Terminal 2 - Chainlit UI:**
```bash
source .venv/bin/activate
chainlit run test_chainlit/app.py --port 8001
```

### Opción 2: Conectar a Azure App Service

Solo ejecuta Chainlit, el servidor ya está en Azure:

```bash
source .venv/bin/activate
# Asegúrate que MCP_SERVER_URL apunta a Azure
chainlit run test_chainlit/app.py --port 8001
```

## Acceso

- **Chainlit UI:** http://localhost:8001

## Identidad para Telemetría

El cliente envía información de identidad al servidor para telemetría:

```python
IDENTITY = {
    "enduser_id": "usuario@empresa.com",
    "service_name": "chainlit_local",
    "project_solution": "system_agent",
    "biz_unit": "credicorp",
    "biz_domain": "ia_corporative",
    "biz_subdomain": "aias",
}
```

## Flujo del Protocolo MCP

Cada interacción genera múltiples requests HTTP:

| Request | Propósito |
|---------|-----------|
| POST /mcp (1º) | Inicializa sesión |
| POST /mcp (2º) | Envía comandos |
| GET /mcp | Long-polling para streaming |
| DELETE /mcp | Cierra sesión |

Esto es comportamiento normal del protocolo streamable-http.

## Dependencias

```bash
pip install chainlit mcp httpx
```

## Troubleshooting

### Error: "No se puede conectar con el servidor MCP"

1. Verifica que el servidor esté corriendo
2. Para Azure: verifica el health check `curl https://your-app.azurewebsites.net/health`
3. Revisa que `MCP_SERVER_URL` sea correcto

### Error: "421 Misdirected Request"

El servidor MCP tiene protección DNS rebinding activa. Configura en el servidor:
```bash
MCP_ALLOW_ALL_HOSTS=true
```
