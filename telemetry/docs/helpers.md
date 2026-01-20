# Helpers

Funciones auxiliares para capturar métricas y propagar contexto.

---

## Resumen

| Función | Propósito |
|---------|-----------|
| `add_response_metadata(response)` | Captura tokens y metadata del SDK |
| `add_tokens(input, output)` | Versión simple para solo tokens |
| `identity_context(...)` | Context manager para propagar identidad |
| `apply_identity_to_span(span)` | Aplica identidad a un span manualmente |

---

## add_response_metadata(response)

**Propósito:** Captura métricas del objeto `response` de **cualquier framework soportado** y crea un span individual por cada llamada LLM.

**Frameworks soportados:**
- Azure AI Foundry SDK
- Microsoft Agent Framework

### Uso

```python
from telemetry.context import add_response_metadata

# Foundry SDK
response = self._openai.responses.create(...)
add_response_metadata(response)  # Auto-detecta Foundry

# Microsoft Agent Framework
response = await agent.run(message)
add_response_metadata(response)  # Auto-detecta MAF
```

### ¿Qué captura?

Crea un span `gen_ai.llm.response` con atributos **normalizados** (estándar Foundry):

| Métrica | Atributo (siempre igual) |
|---------|--------------------------|
| Input tokens | `gen_ai.usage.input_tokens` |
| Output tokens | `gen_ai.usage.output_tokens` |
| Total tokens | `gen_ai.usage.total_tokens` |
| Cached tokens | `gen_ai.usage.cached_tokens` |
| Reasoning tokens | `gen_ai.usage.reasoning_tokens` |
| Response ID | `gen_ai.response.id` |
| Response type | `gen_ai.response.type` |
| Function calls | `gen_ai.response.function_calls` |

### Normalización Automática

Los nombres de atributos se normalizan al estándar Foundry:

| Framework | Original | Exportado como |
|-----------|----------|----------------|
| Foundry | `usage.input_tokens` | `gen_ai.usage.input_tokens` |
| MAF | `usage_details.prompt_tokens` | `gen_ai.usage.input_tokens` |
| Foundry | `usage.output_tokens` | `gen_ai.usage.output_tokens` |
| MAF | `usage_details.completion_tokens` | `gen_ai.usage.output_tokens` |

### ¿Por qué es necesario?

El decorator `@trace_agent` envuelve la función que retorna texto:

```python
@trace_agent                         # ← Aquí solo ve el texto final
def handle_request(...) -> str:
    response = _call_agent()         # ← response.usage existe AQUÍ
    return response.output_text      # ← Solo retorna texto
```

El decorator no puede "ver" `response.usage` porque nunca sale de la función interna. `add_response_metadata()` sirve de puente para reportar esas métricas al contexto de telemetría.

### Arquitectura: Extractores

Internamente usa el módulo `extractors/` para auto-detectar el framework:

```
add_response_metadata(response)
        │
        ▼
┌─────────────────────────┐
│    extract_metadata()   │
│  - ¿Tiene .usage? → Foundry
│  - ¿Tiene .usage_details? → MAF
└─────────────────────────┘
        │
        ▼
ResponseMetadata (normalizado)
        │
        ▼
Span con atributos estándar
```

### Span Individual por Llamada LLM

Cada llamada a `add_response_metadata()` crea un span hijo:

```
gen_ai.agent.invoke
├── gen_ai.llm.response (primera llamada - puede ser function_call)
│   └── input_tokens: 500, output_tokens: 16
├── gen_ai.tool.call
└── gen_ai.llm.response (segunda llamada - respuesta final)
    └── input_tokens: 800, output_tokens: 200
```

### Acumulación de Totales

Los tokens se acumulan en el span padre `gen_ai.agent.invoke`:

```python
LLM call 1: input=500, output=50   → acumula
LLM call 2: input=600, output=100  → acumula
                                   ─────────
Total en span padre: input=1100, output=150
```

---

## add_tokens(input_tokens, output_tokens)

**Propósito:** Versión simplificada para reportar solo tokens.

### Uso

```python
from telemetry.context import add_tokens

if response.usage:
    add_tokens(response.usage.input_tokens, response.usage.output_tokens)
```

### Cuándo Usar

- Si no tienes acceso al response completo
- Si el SDK no es compatible con `add_response_metadata`

### Recomendación

**Preferir `add_response_metadata(response)`** que es más completo y captura toda la metadata disponible.

---

## identity_context(...)

**Propósito:** Context manager para propagar atributos de identidad a todos los spans generados dentro del bloque.

### Uso

```python
from telemetry.context import identity_context

with identity_context(
    enduser_id="usuario@empresa.com",
    service_name="mi_aplicacion",
    project_solution="sistema_central",
    biz_unit="creditos",
    biz_domain="banca_retail",
    biz_subdomain="prestamos_personales",
):
    # Todos los spans dentro de este bloque tendrán estos atributos
    response = client.send(conversation_id, message)
```

### Parámetros

| Parámetro | Atributo OTel | Descripción |
|-----------|---------------|-------------|
| `enduser_id` | `enduser.id` | Usuario persona (email, ID) |
| `service_name` | `service.name` | Aplicación que consume |
| `project_solution` | `project.solution.name` | Solución madre |
| `biz_unit` | `biz.unit` | Unidad de negocio / centro costos |
| `biz_domain` | `biz.domain` | Dominio lógico |
| `biz_subdomain` | `biz.subdomain` | Subdominio |

### Todos los parámetros son opcionales

Solo se agregan al span los parámetros que no son `None`:

```python
with identity_context(enduser_id="user@company.com"):
    # Solo enduser.id se agrega
    pass
```

### Thread-Safe

Cada thread tiene su propio contexto de identidad. Requests concurrentes no interfieren entre sí.

### Propagación Automática

Dentro del `identity_context`, todos los decoradores (`@trace_agent`, `@trace_tool`, etc.) y `add_response_metadata()` aplican automáticamente estos atributos a sus spans.

---

## apply_identity_to_span(span)

**Propósito:** Aplica la identidad actual a un span específico. Uso interno en decoradores.

### Uso

```python
from telemetry.context import apply_identity_to_span
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("my_span") as span:
    apply_identity_to_span(span)  # Aplica identidad si hay context activo
    # ...
```

### Cuándo Usar

- Si creas spans manualmente sin usar decoradores
- En integraciones personalizadas

### Nota

Los decoradores ya llaman a esta función internamente. No necesitas llamarla si usas `@trace_tool`, `@trace_agent`, etc.

---

## Ejemplo Completo

```python
from telemetry import trace_agent
from telemetry.context import add_response_metadata, identity_context

class AgentClient:
    @trace_agent(agent_name="my-agent", model="gpt-4.1-mini")
    def send(self, conversation_id: str, message: str) -> str:
        response = self._call_agent(conversation_id, message)
        return self._process_response(conversation_id, response)
    
    def _call_agent(self, conversation_id, input_data):
        response = self._openai.responses.create(...)
        add_response_metadata(response)  # Captura métricas
        return response

# Uso con identidad
with identity_context(
    enduser_id="carlos@empresa.com",
    service_name="webapp_prod"
):
    client = AgentClient()
    result = client.send(conv_id, "Hola")
```

**Resultado en cada span:**
```json
{
  "enduser.id": "carlos@empresa.com",
  "service.name": "webapp_prod",
  "gen_ai.usage.input_tokens": 500,
  "gen_ai.usage.output_tokens": 50
}
```

---

## Siguiente Paso

- [Identidad](identity.md) - Detalles completos sobre propagación de identidad
- [Atributos](attributes.md) - Lista completa de métricas capturadas
