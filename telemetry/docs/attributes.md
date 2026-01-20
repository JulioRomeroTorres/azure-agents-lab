# Atributos de Telemetría

Lista completa de atributos capturados basados en OpenTelemetry GenAI Semantic Conventions.

---

## Agent

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.agent.name` | string | `@trace_agent` | Nombre del agente |
| `gen_ai.agent.version` | string | `@trace_agent` | Versión del agente |
| `gen_ai.request.model` | string | `@trace_agent` | Modelo LLM usado |

---

## Conversation

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.conversation.id` | string | `@trace_agent` | ID de conversación |
| `gen_ai.thread.id` | string | Manual | ID de thread (sinónimo) |
| `gen_ai.run.id` | string | Manual | ID de ejecución |

---

## Messages

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.user.input` | string | `@trace_agent` | Input del usuario |
| `gen_ai.response.content` | string | `@trace_agent` | Respuesta del agente |
| `gen_ai.response.id` | string | `add_response_metadata` | ID único de respuesta SDK |
| `gen_ai.response.type` | string | `add_response_metadata` | `message` o `function_call` |
| `gen_ai.response.function_calls` | string | `add_response_metadata` | JSON con nombres de functions |
| `gen_ai.response.finish_reason` | string | Manual | `stop`, `tool_calls` |

---

## Tokens (Usage)

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.usage.input_tokens` | int | `add_response_metadata` | Tokens de entrada |
| `gen_ai.usage.output_tokens` | int | `add_response_metadata` | Tokens de salida |
| `gen_ai.usage.total_tokens` | int | Calculado | input + output |
| `gen_ai.usage.cached_tokens` | int | `add_response_metadata` | Tokens cacheados (optimización) |
| `gen_ai.usage.reasoning_tokens` | int | `add_response_metadata` | Tokens de razonamiento (o1) |

### Notas sobre Tokens

- **Acumulación:** Si hay múltiples llamadas LLM, los totales se acumulan en el span padre
- **Spans individuales:** Cada `add_response_metadata()` crea un span `gen_ai.llm.response` con sus propios tokens
- **Cached tokens:** Solo aparece si > 0 (modelos con cache)
- **Reasoning tokens:** Solo aparece si > 0 (modelos o1)

---

## Tools

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.tool.name` | string | `@trace_tool` | Nombre del tool |
| `gen_ai.tool.call_id` | string | Manual | ID de llamada |
| `gen_ai.tool.arguments` | string | `@trace_tool` | Args JSON |
| `gen_ai.tool.result` | string | `@trace_tool` | Resultado |
| `gen_ai.tool.error` | string | Manual | Error si falló |

---

## Retrieval (RAG)

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.retrieval.source` | string | `@trace_retrieval` | Fuente (AI Search, Cosmos, etc) |
| `gen_ai.retrieval.query` | string | `@trace_retrieval` | Query de búsqueda |
| `gen_ai.retrieval.top_k` | int | `@trace_retrieval` | Top K solicitado |
| `gen_ai.retrieval.doc_ids` | string | `@trace_retrieval` | JSON con IDs de docs encontrados |

---

## Multi-Agent / A2A

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `gen_ai.workflow.name` | string | `@trace_workflow` | Nombre del workflow |
| `gen_ai.workflow.step` | int | `@trace_workflow` | Paso actual |
| `gen_ai.agent.parent` | string | `@trace_a2a` | Agente que delega |
| `gen_ai.agent.child` | string | `@trace_a2a` | Agente que recibe |

---

## Identity (Usuario y Contexto de Negocio)

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `enduser.id` | string | `identity_context` | Usuario persona (email, ID) |
| `service.name` | string | `identity_context` | Aplicación consumidora |
| `project.solution.name` | string | `identity_context` | Solución madre/principal |
| `biz.unit` | string | `identity_context` | Unidad de negocio / centro costos |
| `biz.domain` | string | `identity_context` | Dominio lógico |
| `biz.subdomain` | string | `identity_context` | Subdominio |

### Notas sobre Identity

- `enduser.id` es el estándar OTel para identificar al usuario final
- `service.name` es útil cuando el agente es consumido por otras aplicaciones
- Los atributos `biz.*` son personalizados para segmentación de negocio
- Todos se propagan automáticamente a spans hijos

---

## Timing

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `timestamp.start` | string | Decorators | Inicio ISO8601 UTC |
| `timestamp.end` | string | Decorators | Fin ISO8601 UTC |
| `duration_ms` | float | Decorators | Duración en milisegundos |
| `timestamp` | string | `add_response_metadata` | Timestamp del response |

---

## Errors

| Atributo | Tipo | Capturado por | Descripción |
|----------|------|---------------|-------------|
| `error` | bool | OpenTelemetry | `true` si hubo error |
| `error.type` | string | Manual | Tipo de error |
| `error.message` | string | Manual | Mensaje de error |

---

## Nombres de Spans

| Nombre de Span | Decorator | Descripción |
|----------------|-----------|-------------|
| `gen_ai.agent.invoke` | `@trace_agent` | Span raíz del agente |
| `gen_ai.llm.response` | `add_response_metadata` | Cada respuesta LLM individual |
| `gen_ai.tool.call` | `@trace_tool` | Ejecución de tool |
| `gen_ai.retrieval` | `@trace_retrieval` | Búsqueda RAG |
| `gen_ai.llm.call` | `@trace_llm` | Llamada LLM directa |
| `gen_ai.agent.delegate` | `@trace_a2a` | Delegación A2A |
| `gen_ai.workflow.step` | `@trace_workflow` | Paso de workflow |

---

## Jerarquía de Spans Típica

```
gen_ai.agent.invoke (4500ms total)
│   gen_ai.agent.name: "my-agent"
│   gen_ai.conversation.id: "conv_abc123"
│   gen_ai.usage.input_tokens: 2560 (acumulado)
│   gen_ai.usage.output_tokens: 262 (acumulado)
│   enduser.id: "user@company.com"
│
├── gen_ai.llm.response (50ms)
│   │   gen_ai.response.type: "function_call"
│   │   gen_ai.response.id: "resp_abc123"
│   │   gen_ai.response.function_calls: ["search_templates"]
│   │   gen_ai.usage.input_tokens: 500
│   │   gen_ai.usage.output_tokens: 16
│   │   enduser.id: "user@company.com"
│
├── gen_ai.tool.call (1000ms)
│   │   gen_ai.tool.name: "search_templates"
│   │   gen_ai.tool.arguments: {"query": "vacaciones"}
│   │   gen_ai.tool.result: "[{...}]"
│   │   enduser.id: "user@company.com"
│   │
│   └── gen_ai.retrieval (950ms)
│       gen_ai.retrieval.source: "azure_ai_search"
│       gen_ai.retrieval.query: "vacaciones"
│       gen_ai.retrieval.doc_ids: ["doc123"]
│       enduser.id: "user@company.com"
│
└── gen_ai.llm.response (3000ms)
        gen_ai.response.type: "message"
        gen_ai.response.id: "resp_def456"
        gen_ai.usage.input_tokens: 2060
        gen_ai.usage.output_tokens: 246
        enduser.id: "user@company.com"
```

---

## Siguiente Paso

- [Exporters](exporters.md) - Configuración de destinos
- [Ejemplos](examples.md) - Patrones de uso
