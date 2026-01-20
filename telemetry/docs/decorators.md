# Decorators

Referencia completa de todos los decoradores disponibles para instrumentar código.

---

## Resumen

| Decorator | Uso | Span Generado |
|-----------|-----|---------------|
| `@trace_tool` | Funciones tool | `gen_ai.tool.call` |
| `@trace_agent` | Handler principal | `gen_ai.agent.invoke` |
| `@trace_retrieval` | Búsquedas RAG | `gen_ai.retrieval` |
| `@trace_llm` | Llamadas LLM directas | `gen_ai.llm.call` |
| `@trace_a2a` | Agent-to-Agent | `gen_ai.agent.delegate` |
| `@trace_workflow` | Pasos de workflow | `gen_ai.workflow.step` |

---

## @trace_tool

Instrumenta funciones que actúan como tools del agente.

### Uso

```python
from telemetry import trace_tool

@trace_tool
def search_templates(query: str, conversation_id: str = None) -> str:
    """Busca plantillas en Azure AI Search."""
    results = search_index(query)
    return json.dumps(results)
```

### Atributos Capturados

| Atributo | Descripción |
|----------|-------------|
| `gen_ai.tool.name` | Nombre de la función (`search_templates`) |
| `gen_ai.tool.arguments` | JSON con los kwargs |
| `gen_ai.tool.result` | Resultado retornado |
| `timestamp.start` | Inicio ISO8601 |
| `timestamp.end` | Fin ISO8601 |
| `duration_ms` | Duración en milisegundos |

### Consideraciones

- El decorator captura `**kwargs` automáticamente
- El resultado se trunca si es muy largo
- Propaga identidad si hay `identity_context` activo

---

## @trace_agent

Instrumenta el handler principal del agente. Crea el span raíz.

### Uso

```python
from telemetry import trace_agent

@trace_agent(agent_name="my-agent", model="gpt-4.1-mini")
def handle_request(conversation_id: str, message: str) -> str:
    response = call_sdk()
    return response.output_text
```

### Parámetros

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `agent_name` | str | No | Nombre del agente (default: nombre función) |
| `model` | str | No | Modelo LLM usado |

### Firma de Función Requerida

El decorator detecta automáticamente:

```python
# Función standalone
def func(conversation_id, message, **kwargs)

# Método de clase
def method(self, conversation_id, message, **kwargs)
```

### Atributos Capturados

| Atributo | Descripción |
|----------|-------------|
| `gen_ai.agent.name` | Nombre del agente |
| `gen_ai.request.model` | Modelo LLM |
| `gen_ai.conversation.id` | ID de conversación |
| `gen_ai.user.input` | Mensaje del usuario |
| `gen_ai.response.content` | Respuesta final |
| `gen_ai.usage.input_tokens` | Total tokens entrada (acumulado) |
| `gen_ai.usage.output_tokens` | Total tokens salida (acumulado) |
| `gen_ai.usage.total_tokens` | Total combinado |
| `gen_ai.usage.cached_tokens` | Tokens cacheados (si > 0) |
| `gen_ai.usage.reasoning_tokens` | Tokens razonamiento (si > 0) |

### Captura de Tokens

Los tokens se acumulan automáticamente si usas `add_response_metadata()`:

```python
@trace_agent(agent_name="my-agent", model="gpt-4.1-mini")
def send(self, conversation_id, message):
    response1 = call_sdk()
    add_response_metadata(response1)  # 500 input, 50 output
    
    response2 = call_sdk()
    add_response_metadata(response2)  # 600 input, 100 output
    
    return response2.output_text
    # Span tendrá: input=1100, output=150
```

---

## @trace_retrieval(source)

Instrumenta funciones de búsqueda y RAG.

### Uso

```python
from telemetry import trace_retrieval

@trace_retrieval("azure_ai_search")
def search_index(query: str) -> list:
    response = httpx.post(url, json={"search": query})
    return response.json()["value"]
```

### Parámetros

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `source` | str | Sí | Fuente de datos (azure_ai_search, cosmos, etc) |

### Atributos Capturados

| Atributo | Descripción |
|----------|-------------|
| `gen_ai.retrieval.source` | Fuente especificada |
| `gen_ai.retrieval.query` | Query de búsqueda |
| `gen_ai.retrieval.top_k` | Top K si se especifica |
| `gen_ai.retrieval.doc_ids` | JSON con IDs de documentos |

### Extracción Automática de doc_ids

Si el resultado es una lista de dicts con `doc_id`:

```python
@trace_retrieval("my_index")
def search(query):
    return [{"doc_id": "abc"}, {"doc_id": "def"}]
    # doc_ids: ["abc", "def"]
```

---

## @trace_llm(model)

Instrumenta llamadas directas a LLM (sin Foundry Agent).

### Uso

```python
from telemetry import trace_llm

@trace_llm(model="gpt-4.1-mini")
def call_openai(prompt):
    return openai.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}]
    )
```

### Parámetros

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `model` | str | No | Nombre del modelo |

### Captura Automática de Tokens

Si el response tiene `.usage`, se capturan automáticamente:

```python
# Si response.usage.input_tokens y response.usage.output_tokens existen
# Se capturan automáticamente
```

---

## @trace_a2a(parent_agent)

Instrumenta llamadas Agent-to-Agent.

### Uso

```python
from telemetry import trace_a2a

@trace_a2a(parent_agent="orchestrator")
def delegate_to_specialist(agent_name: str, task: str):
    return specialist_client.send(agent_name, task)
```

### Parámetros

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `parent_agent` | str | No | Nombre del agente padre |

### Atributos Capturados

| Atributo | Descripción |
|----------|-------------|
| `gen_ai.agent.parent` | Agente que delega |
| `gen_ai.agent.child` | Agente que recibe |

---

## @trace_workflow(name)

Instrumenta pasos de workflows complejos.

### Uso

```python
from telemetry import trace_workflow

@trace_workflow("document_processing")
def extract(data, step: int = 1):
    return {"text": "..."}

@trace_workflow("document_processing")
def analyze(data, step: int = 2):
    return {"analysis": "..."}

# Ejecución
result = extract(data, step=1)
result = analyze(result, step=2)
```

### Parámetros

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|-----------|-------------|
| `name` | str | Sí | Nombre del workflow |

### Atributos Capturados

| Atributo | Descripción |
|----------|-------------|
| `gen_ai.workflow.name` | Nombre del workflow |
| `gen_ai.workflow.step` | Número de paso (si se pasa) |

---

## Combinación de Decoradores

Puedes combinar decoradores para crear jerarquías de spans:

```python
@trace_tool                          # Span padre
def search_templates(query):
    results = _search_in_index(query)
    return json.dumps(results)

@trace_retrieval("azure_ai_search")  # Span hijo
def _search_in_index(query):
    return httpx.post(...).json()
```

**Jerarquía resultante:**
```
gen_ai.tool.call (search_templates)
└── gen_ai.retrieval (azure_ai_search)
```

### Regla

El decorator más externo crea el span padre.

---

## Propagación de Identidad

Todos los decoradores propagan automáticamente la identidad si hay un `identity_context` activo:

```python
from telemetry.context import identity_context

with identity_context(enduser_id="user@company.com"):
    result = search_templates("vacaciones")
    # El span tendrá enduser.id: "user@company.com"
```

Ver [Identidad](identity.md) para más detalles.

---

## Siguiente Paso

- [Helpers](helpers.md) - add_response_metadata, identity_context
- [Atributos](attributes.md) - Lista completa de métricas
