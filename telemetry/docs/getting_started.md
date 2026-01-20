# Guía de Inicio

Instalación, configuración y primer uso de la librería de telemetría.

---

## Requisitos

- Python 3.9+
- Proyecto con agentes (Foundry SDK o Microsoft Agent Framework)
- Dependencias OpenTelemetry

---

## Instalación

### Dependencias

```bash
pip install opentelemetry-api opentelemetry-sdk azure-monitor-opentelemetry-exporter
```

### Verificar instalación

```python
from opentelemetry import trace
print(trace.get_tracer_provider())  # Debe mostrar un provider
```

---

## Configuración

### 1. Variables de configuración

Crear o actualizar `config.py`:

```python
import os
from dotenv import load_dotenv

load_dotenv()

# Modo: "local" | "cloud" | "disabled"
TELEMETRY_MODE = os.environ.get("TELEMETRY_MODE", "local")
TELEMETRY_SERVICE_NAME = os.environ.get("TELEMETRY_SERVICE_NAME", "my-agent")
TELEMETRY_SERVICE_VERSION = os.environ.get("TELEMETRY_SERVICE_VERSION", "1.0.0")

# Para cloud (Application Insights)
APPINSIGHTS_CONNECTION_STRING = os.environ.get("APPINSIGHTS_CONNECTION_STRING")
```

### 2. Archivo `.env`

```bash
# Desarrollo
TELEMETRY_MODE=local
TELEMETRY_SERVICE_NAME=drafting-agent

# Producción
# TELEMETRY_MODE=cloud
# APPINSIGHTS_CONNECTION_STRING=InstrumentationKey=...;IngestionEndpoint=...
```

---

## Inicialización

### Punto de entrada (main.py o server.py)

```python
import config
from telemetry import auto_instrument

# ⚠️ IMPORTANTE: Inicializar ANTES de importar módulos con decoradores
if config.TELEMETRY_MODE == "cloud":
    auto_instrument(
        config.TELEMETRY_SERVICE_NAME,
        connection_string=config.APPINSIGHTS_CONNECTION_STRING,
        service_version=config.TELEMETRY_SERVICE_VERSION,
    )
elif config.TELEMETRY_MODE == "local":
    auto_instrument(
        config.TELEMETRY_SERVICE_NAME,
        local_export=True,
        service_version=config.TELEMETRY_SERVICE_VERSION,
    )
# else: disabled - no telemetry

# Después de inicializar, importar el resto
from services import AgentClient
```

### ¿Por qué antes de importar?

Los decoradores (`@trace_agent`, etc.) necesitan que el tracer esté configurado cuando Python carga las funciones decoradas. Si importas antes de `auto_instrument()`, los decoradores no encontrarán tracer y serán no-ops.

---

## Primer Instrumentación

### Handler del Agente

```python
# services/agent_client.py
from telemetry import trace_agent
from telemetry.context import add_response_metadata

class AgentClient:
    
    @trace_agent(agent_name="my-agent", model="gpt-4.1-mini")
    def send(self, conversation_id: str, message: str) -> str:
        """Handler principal decorado."""
        response = self._call_agent(conversation_id, message)
        return self._process_response(conversation_id, response)
    
    def _call_agent(self, conversation_id: str, input_data) -> Any:
        response = self._openai.responses.create(
            conversation=conversation_id,
            input=input_data,
            extra_body={"agent": {"name": self.agent_name, "type": "agent_reference"}},
        )
        # Capturar métricas del response
        add_response_metadata(response)
        return response
```

### Tools

```python
# tools/my_tool.py
from telemetry import trace_tool

@trace_tool
def my_tool(query: str) -> str:
    """Tool decorado - captura nombre, args, resultado, duración."""
    result = process(query)
    return result
```

---

## Verificación

### Modo Local

Los traces se exportan a `data_export/traces/`:

```bash
# Ver último trace
cat data_export/traces/*.json | jq .
```

**Salida esperada:**
```json
[
  {
    "name": "gen_ai.agent.invoke",
    "attributes": {
      "gen_ai.agent.name": "my-agent",
      "gen_ai.usage.input_tokens": 1500,
      "gen_ai.usage.output_tokens": 200
    }
  }
]
```

### Modo Cloud

1. Azure Portal → Application Insights
2. Transaction Search
3. Buscar por operation name: `gen_ai.agent.invoke`

---

## Orden de Pasos

```
1. Configurar variables (config.py, .env)
       ↓
2. Llamar auto_instrument() en punto de entrada
       ↓
3. Importar módulos con decoradores
       ↓
4. Agregar @trace_agent, @trace_tool, etc.
       ↓
5. Llamar add_response_metadata() donde tengas response.usage
       ↓
6. Ejecutar y verificar traces
```

---

## Siguiente Paso

- [Decorators](decorators.md) - Referencia completa de decoradores
- [Helpers](helpers.md) - add_response_metadata, identity_context
