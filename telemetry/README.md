# Telemetry for Foundry Agent Service

Librería de telemetría basada en OpenTelemetry para capturar métricas detalladas de agentes Microsoft Foundry.

## Características

- ✅ **No invasiva:** Decoradores simples, sin modificar lógica de negocio
- ✅ **Captura granular:** Un span por cada llamada LLM individual
- ✅ **Tokens detallados:** input, output, cached, reasoning tokens
- ✅ **Propagación de identidad:** Usuario, aplicación, contexto de negocio en cada span
- ✅ **Múltiples destinos:** Archivos locales o Azure Application Insights
- ✅ **Thread-safe:** Soporte para requests concurrentes

---

## Quick Start

### 1. Inicializar (en punto de entrada)

```python
import config
from telemetry import auto_instrument

# ANTES de importar módulos que usen decoradores
if config.TELEMETRY_MODE == "local":
    auto_instrument(config.TELEMETRY_SERVICE_NAME, local_export=True)
elif config.TELEMETRY_MODE == "cloud":
    auto_instrument(
        config.TELEMETRY_SERVICE_NAME,
        connection_string=config.APPINSIGHTS_CONNECTION_STRING
    )
```

### 2. Decorar handler del agente

```python
from telemetry import trace_agent
from telemetry.context import add_response_metadata

@trace_agent(agent_name="my-agent", model="gpt-4.1-mini")
def handle_request(conversation_id, message):
    response = call_sdk()
    add_response_metadata(response)  # Captura tokens y metadata
    return response.output_text
```

### 3. Decorar tools

```python
from telemetry import trace_tool

@trace_tool
def my_tool(query: str) -> str:
    return result
```

### 4. (Opcional) Propagar identidad

```python
from telemetry.context import identity_context

with identity_context(
    enduser_id="usuario@empresa.com",
    service_name="mi_app",
    biz_unit="finanzas"
):
    response = client.send(conversation_id, message)
```

---

## Documentación Completa

| Documento | Contenido |
|-----------|-----------|
| [Guía de Inicio](docs/getting_started.md) | Instalación, configuración, primer uso |
| [Decorators](docs/decorators.md) | Referencia completa de todos los decoradores |
| [Helpers](docs/helpers.md) | add_response_metadata, add_tokens, identity_context |
| [Atributos](docs/attributes.md) | Lista completa de métricas capturadas |
| [Exporters](docs/exporters.md) | Configuración Local vs Cloud |
| [Identidad](docs/identity.md) | Propagación de contexto de usuario |
| [Frameworks](docs/frameworks.md) | Foundry SDK, Agent Framework, extensibilidad |
| [Arquitectura](docs/architecture.md) | Diseño interno y flujo de datos |
| [Ejemplos](docs/examples.md) | Patrones de uso completos |

---

## Estructura de Archivos

```
telemetry/
├── __init__.py       # Exports públicos
├── auto.py           # auto_instrument()
├── core.py           # AgentTracer (clase principal)
├── decorators.py     # @trace_tool, @trace_agent, etc.
├── context.py        # add_response_metadata(), identity_context()
├── attributes.py     # Constantes OpenTelemetry
├── extractors/       # Framework-agnostic metadata extraction
│   ├── __init__.py   # Auto-detección + registro
│   ├── base.py       # ResponseMetadata, BaseExtractor
│   ├── foundry.py    # Azure AI Foundry SDK
│   └── agent_framework.py  # Microsoft Agent Framework
├── exporters/        # Local JSON y App Insights
│   ├── local.py
│   └── appinsights.py
└── docs/             # Documentación
```

---

## Variables de Entorno

```bash
# En config.py o .env
TELEMETRY_MODE=local            # local | cloud | disabled
TELEMETRY_SERVICE_NAME=my-agent
TELEMETRY_SERVICE_VERSION=1.0.0
APPINSIGHTS_CONNECTION_STRING=InstrumentationKey=...  # Solo para cloud
```

---

## Resultado: Jerarquía de Spans

```
gen_ai.agent.invoke (4500ms)
│   gen_ai.agent.name: my-agent
│   gen_ai.usage.input_tokens: 2560
│   gen_ai.usage.output_tokens: 262
│   enduser.id: usuario@empresa.com
│
├── gen_ai.llm.response
│   │   gen_ai.response.type: function_call
│   │   gen_ai.response.id: resp_abc123
│   │   gen_ai.usage.input_tokens: 500
│
├── gen_ai.tool.call
│   │   gen_ai.tool.name: search_templates
│   │
│   └── gen_ai.retrieval
│       gen_ai.retrieval.source: azure_ai_search
│       gen_ai.retrieval.doc_ids: ["doc123"]
│
└── gen_ai.llm.response
        gen_ai.response.type: message
        gen_ai.usage.input_tokens: 800
```

---

## Soporte

- **Foundry SDK:** Azure AI Projects (OpenAI Agents SDK)
- **Modelos:** Cualquier modelo desplegado en Foundry
- **Transport:** stdio, streamable-http (MCP)
