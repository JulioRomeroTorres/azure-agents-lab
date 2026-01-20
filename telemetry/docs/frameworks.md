# Frameworks Soportados

Guía de compatibilidad con diferentes frameworks de agentes.

---

## Frameworks Actualmente Soportados

| Framework | Extractor | Estado |
|-----------|-----------|--------|
| Azure AI Foundry SDK | `FoundryExtractor` | ✅ Producción |
| Microsoft Agent Framework | `AgentFrameworkExtractor` | ✅ Producción |

---

## Azure AI Foundry SDK

### Estructura del Response

```python
response = openai.responses.create(
    conversation=conversation_id,
    input=message,
    extra_body={"agent": {"name": agent_name, "type": "agent_reference"}},
)

# Estructura
response.id                         # "resp_abc123..."
response.usage.input_tokens         # 500
response.usage.output_tokens        # 50
response.usage.input_tokens_details.cached_tokens
response.usage.output_tokens_details.reasoning_tokens
response.output                     # Lista de items
response.output[0].type             # "function_call" | "message"
```

### Uso

```python
from telemetry.context import add_response_metadata

response = openai.responses.create(...)
add_response_metadata(response)  # Auto-detecta Foundry SDK
```

### Detección

El `FoundryExtractor` detecta responses de Foundry por:
- Tiene `.usage` con `.input_tokens`
- Tiene `.output` como lista

---

## Microsoft Agent Framework

### Estructura del Response (AgentRunResponse)

```python
response = await agent.run(message)

# Estructura
response.response_id                # ID único
response.usage_details              # Información de tokens
    .prompt_tokens                  # Tokens de entrada
    .completion_tokens              # Tokens de salida
    .total_tokens                   # Total
response.messages                   # Lista de ChatMessageContent
response.text                       # Contenido de texto
response.value                      # Structured output
```

### Uso

```python
from telemetry.context import add_response_metadata

response = await agent.run(message)
add_response_metadata(response)  # Auto-detecta Agent Framework
```

### Detección

El `AgentFrameworkExtractor` detecta responses de MAF por:
- Tiene `.usage_details` (no `.usage`)
- Tiene `.messages` como lista

---

## Mapping de Campos

| Concepto | Foundry SDK | Agent Framework | Normalizado |
|----------|-------------|-----------------|-------------|
| Tokens entrada | `usage.input_tokens` | `usage_details.prompt_tokens` | `input_tokens` |
| Tokens salida | `usage.output_tokens` | `usage_details.completion_tokens` | `output_tokens` |
| Response ID | `id` | `response_id` | `response_id` |
| Function calls | `output[].type` | `messages[].items[]` | `function_calls` |

---

## Agregar Nuevo Framework

Para soportar un framework adicional:

### 1. Crear extractor

```python
# telemetry/extractors/my_framework.py
from telemetry.extractors.base import BaseExtractor, ResponseMetadata

class MyFrameworkExtractor(BaseExtractor):
    @property
    def name(self) -> str:
        return "my_framework"
    
    def can_extract(self, response) -> bool:
        # Retorna True si es un response de tu framework
        return hasattr(response, 'my_unique_attribute')
    
    def extract(self, response) -> ResponseMetadata:
        return ResponseMetadata(
            response_id=response.id,
            input_tokens=response.tokens.input,
            output_tokens=response.tokens.output,
            response_type="message",
        )
```

### 2. Registrar extractor

```python
# En tu código de inicialización
from telemetry.extractors import register_extractor
from telemetry.extractors.my_framework import MyFrameworkExtractor

register_extractor(MyFrameworkExtractor())

# O con alta prioridad (se evalúa primero)
register_extractor(MyFrameworkExtractor(), priority=0)
```

### 3. Uso automático

```python
response = my_framework.run(...)
add_response_metadata(response)  # Ahora funciona
```

---

## Comportamiento Cuando No Se Reconoce

Si `add_response_metadata()` recibe un response de framework no soportado:

- No lanza error
- Es un **no-op silencioso**
- El código continúa normalmente

Esto permite usar la misma función en código que puede recibir diferentes tipos de responses.

---

## Verificar Extractores Registrados

```python
from telemetry.extractors import get_registered_extractors

for extractor in get_registered_extractors():
    print(f"- {extractor.name}")
```

**Salida:**
```
- foundry
- agent_framework
```
