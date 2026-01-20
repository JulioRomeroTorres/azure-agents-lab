# Arquitectura

Diseño interno y flujo de datos de la librería de telemetría.

---

## Diagrama de Componentes

```
┌─────────────────────────────────────────────────────────────────┐
│                        Tu Código                                │
├─────────────────────────────────────────────────────────────────┤
│  @trace_agent      @trace_tool      @trace_retrieval            │
│       │                 │                  │                    │
│       ▼                 ▼                  ▼                    │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                   decorators.py                          │    │
│  │  - Crea spans con atributos                             │    │
│  │  - Llama apply_identity_to_span()                       │    │
│  └─────────────────────────────────────────────────────────┘    │
│                            │                                    │
│                            ▼                                    │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                     core.py                              │    │
│  │  - AgentTracer (wrapper de OTel Tracer)                 │    │
│  │  - agent_span(), tool_span(), retrieval_span()          │    │
│  └─────────────────────────────────────────────────────────┘    │
│                            │                                    │
│                            ▼                                    │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                   context.py                             │    │
│  │  - add_response_metadata() → usa extractors              │    │
│  │  - identity_context() → propagación de identidad        │    │
│  │  - metrics_context() → acumulación de tokens            │    │
│  └─────────────────────────────────────────────────────────┘    │
│                            │                                    │
│                            ▼                                    │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                   extractors/                            │    │
│  │  - base.py: ResponseMetadata, BaseExtractor             │    │
│  │  - foundry.py: FoundryExtractor                         │    │
│  │  - agent_framework.py: AgentFrameworkExtractor          │    │
│  │  - Auto-detección de framework                          │    │
│  └─────────────────────────────────────────────────────────┘    │
│                            │                                    │
└────────────────────────────┼────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     OpenTelemetry SDK                           │
├─────────────────────────────────────────────────────────────────┤
│  TracerProvider → Tracer → Spans                               │
│         │                                                       │
│         ▼                                                       │
│  ┌─────────────┐    ┌─────────────────────────┐                │
│  │   Local     │    │   Application Insights   │                │
│  │  Exporter   │    │       Exporter           │                │
│  └─────────────┘    └─────────────────────────┘                │
│         │                      │                                │
│         ▼                      ▼                                │
│  data_export/            Azure Monitor                          │
│  traces/*.json           (cloud)                                │
└─────────────────────────────────────────────────────────────────┘
```

---

## Flujo de Datos

### 1. Inicialización

```python
auto_instrument("my-agent", local_export=True)
```

1. `auto.py` crea un `AgentTracer` con el exporter seleccionado
2. Configura el `TracerProvider` de OpenTelemetry
3. Almacena el tracer en variable global thread-safe

### 2. Request entra

```python
with identity_context(enduser_id="user@company.com"):
    response = client.send(conv_id, message)
```

1. `identity_context` guarda identidad en thread-local storage
2. La identidad está disponible para todos los spans dentro del bloque

### 3. Decorator @trace_agent

```python
@trace_agent(agent_name="my-agent", model="gpt-4.1-mini")
def send(self, conversation_id, message):
```

1. Crea span `gen_ai.agent.invoke`
2. Aplica identidad: `apply_identity_to_span(span)`
3. Inicia `metrics_context()` para acumulación de tokens
4. Ejecuta la función
5. Al terminar, agrega tokens acumulados al span

### 4. Llamada SDK + add_response_metadata

```python
response = self._openai.responses.create(...)
add_response_metadata(response)
```

1. Lee `response.usage` (tokens, response_id)
2. Crea span hijo `gen_ai.llm.response` con métricas individuales
3. Aplica identidad al span
4. Acumula tokens en el contexto padre

### 5. Decorator @trace_tool

```python
@trace_tool
def search_templates(query):
```

1. Crea span `gen_ai.tool.call`
2. Aplica identidad
3. Captura argumentos y resultado

### 6. Finalización

1. Spans se cierran en orden inverso (LIFO)
2. Exporter recibe los spans
3. Local: escribe JSON a filesystem
4. Cloud: envía batch a Application Insights

---

## Componentes Principales

### AgentTracer (core.py)

Wrapper sobre el Tracer de OpenTelemetry con métodos especializados:

```python
class AgentTracer:
    def agent_span(self, conversation_id, agent_name, model, user_input)
    def tool_span(self, tool_name, arguments)
    def retrieval_span(self, source, query, top_k)
    def llm_span(self, model)
```

### Decorators (decorators.py)

Funciones que envuelven código de usuario:

- Obtienen tracer con `get_tracer()`
- Crean span apropiado
- Aplican identidad
- Capturan resultado/error
- Cierran span

### Context (context.py)

Gestión de estado thread-local:

- **metrics_context:** Acumula tokens de múltiples llamadas LLM
- **identity_context:** Almacena identidad para propagar a spans
- **add_response_metadata:** Crea spans individuales por respuesta LLM

### Exporters (exporters/)

- **LocalSpanExporter:** Escribe JSON a `data_export/traces/`
- **AzureMonitorTraceExporter:** Envía a Application Insights

---

## Thread Safety

La librería es thread-safe para requests concurrentes:

```python
# Thread 1
with identity_context(enduser_id="user1@company.com"):
    client.send(...)  # Spans tienen user1

# Thread 2 (concurrente)
with identity_context(enduser_id="user2@company.com"):
    client.send(...)  # Spans tienen user2
```

**Implementación:**

```python
import threading

_local = threading.local()

def _get_identity():
    if not hasattr(_local, 'identity'):
        _local.identity = None
    return _local.identity
```

Cada thread tiene su propio storage, sin locks.

---

## Consideraciones de Performance

### Overhead por Span

| Operación | Tiempo |
|-----------|--------|
| Crear span | ~50μs |
| Set attribute | ~5μs |
| Cerrar span | ~20μs |

### Recomendaciones

1. **No instrumentar loops internos:** Crear spans en boundaries, no en cada iteración
2. **Truncar resultados largos:** El `tool_result` muy largo impacta memoria
3. **Batch en cloud:** Application Insights usa batching, no envía cada span individualmente

---

## Extensibilidad

### Agregar nuevo decorator

```python
# En decorators.py
from telemetry.context import apply_identity_to_span

def trace_my_operation(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        tracer = get_tracer()
        if not tracer:
            return func(*args, **kwargs)
        
        with tracer._tracer.start_as_current_span("my_operation") as span:
            apply_identity_to_span(span)  # Propagar identidad
            span.set_attribute("my.attribute", "value")
            return func(*args, **kwargs)
    return wrapper
```

### Agregar nuevo exporter

```python
# En exporters/my_exporter.py
from opentelemetry.sdk.trace.export import SpanExporter

class MyExporter(SpanExporter):
    def export(self, spans):
        for span in spans:
            # Enviar a mi sistema
            pass
        return SpanExportResult.SUCCESS
```

---

## Siguiente Paso

- [Ejemplos](examples.md) - Patrones de uso completos
