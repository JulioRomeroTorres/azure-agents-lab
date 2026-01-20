# Propagación de Identidad

Cómo propagar atributos de usuario y contexto de negocio a todos los spans de telemetría.

---

## ¿Por qué?

Sin identidad, los traces son anónimos:

```json
{
  "name": "gen_ai.agent.invoke",
  "attributes": {
    "gen_ai.agent.name": "my-agent"
    // ¿Quién llamó? ¿Desde qué app? ¿Qué área de negocio?
  }
}
```

Con identidad, puedes:

- **Analizar por usuario:** ¿Cuántas llamadas hizo cada usuario?
- **Segmentar por aplicación:** ¿Qué apps consumen más el agente?
- **Atribuir costos:** ¿Qué unidad de negocio genera más tokens?
- **Debugging:** ¿Qué usuario reportó el problema?

---

## Atributos Disponibles

| Parámetro | Atributo OTel | Estándar | Uso |
|-----------|---------------|----------|-----|
| `enduser_id` | `enduser.id` | OTel General Identity | Usuario persona (email, ID) |
| `service_name` | `service.name` | OTel Service Identity | Aplicación consumidora |
| `project_solution` | `project.solution.name` | Custom | Solución madre/principal |
| `biz_unit` | `biz.unit` | Custom | Unidad de negocio / centro costos |
| `biz_domain` | `biz.domain` | Custom | Dominio lógico alto nivel |
| `biz_subdomain` | `biz.subdomain` | Custom | Subdominio específico |

---

## Integración con MCP Server

La forma más limpia es pasar la identidad como parámetros del tool MCP:

### Definición del Tool (server.py)

```python
from telemetry.context import identity_context

@mcp.tool()
def send_message(
    message: str,
    conversation_id: str = None,
    # Parámetros de identidad opcionales
    enduser_id: str = None,
    service_name: str = None,
    project_solution: str = None,
    biz_unit: str = None,
    biz_domain: str = None,
    biz_subdomain: str = None,
) -> dict:
    """Envía mensaje al agente con contexto de identidad."""
    
    # Ejecutar con contexto de identidad
    with identity_context(
        enduser_id=enduser_id,
        service_name=service_name,
        project_solution=project_solution,
        biz_unit=biz_unit,
        biz_domain=biz_domain,
        biz_subdomain=biz_subdomain,
    ):
        response = client.send(conversation_id, message)
    
    return {"conversation_id": conversation_id, "response": response}
```

### Llamada desde Cliente

```python
result = await session.call_tool(
    "send_message",
    {
        "message": "Necesito plantilla de vacaciones",
        "enduser_id": "carlos@empresa.com",
        "service_name": "webapp_prod",
        "project_solution": "sistema_hr",
        "biz_unit": "recursos_humanos",
        "biz_domain": "capital_humano",
        "biz_subdomain": "licencias",
    }
)
```

---

## Integración Directa (sin MCP)

Si llamas al agente directamente:

```python
from telemetry.context import identity_context
from services import AgentClient

client = AgentClient()

with identity_context(
    enduser_id="carlos@empresa.com",
    service_name="cli_tool",
    biz_unit="it_operations",
):
    response = client.send(conversation_id, "Hola")
```

---

## Resultado en Spans

Cada span dentro del `identity_context` tendrá los atributos:

```json
{
  "trace_id": "abc123...",
  "name": "gen_ai.agent.invoke",
  "attributes": {
    "gen_ai.agent.name": "my-agent",
    "gen_ai.usage.input_tokens": 500,
    "enduser.id": "carlos@empresa.com",
    "service.name": "webapp_prod",
    "project.solution.name": "sistema_hr",
    "biz.unit": "recursos_humanos",
    "biz.domain": "capital_humano",
    "biz.subdomain": "licencias"
  }
}
```

**Todos los spans hijos también heredan estos atributos:**

```
gen_ai.agent.invoke
│   enduser.id: carlos@empresa.com
│   biz.unit: recursos_humanos
│
├── gen_ai.llm.response
│   enduser.id: carlos@empresa.com  ✓
│   biz.unit: recursos_humanos      ✓
│
├── gen_ai.tool.call
│   enduser.id: carlos@empresa.com  ✓
│   biz.unit: recursos_humanos      ✓
│
└── gen_ai.retrieval
    enduser.id: carlos@empresa.com  ✓
    biz.unit: recursos_humanos      ✓
```

---

## Consideraciones

### Thread-Safety

`identity_context` usa almacenamiento thread-local. Cada request en un servidor web tiene su propio contexto de identidad. Requests concurrentes no interfieren.

### Parámetros Opcionales

Todos los parámetros son opcionales. Solo los que no son `None` se agregan al span:

```python
# Solo agrega enduser.id
with identity_context(enduser_id="user@company.com"):
    pass
```

### No Invasivo

La identidad no modifica la lógica de negocio. Es puramente para telemetría:

```python
# Tu código sigue igual
response = client.send(conversation_id, message)

# Solo agregas el wrapper
with identity_context(enduser_id="..."):
    response = client.send(conversation_id, message)
```

### Application Insights

El atributo `enduser.id` es especial en Application Insights:

- Se usa para calcular métricas de "Users" y "Sessions"
- Permite segmentar por usuario en dashboards
- Habilita "User Flows" para ver comportamiento

---

## Queries de Ejemplo (KQL)

### Uso por Usuario

```kusto
traces
| where name == "gen_ai.agent.invoke"
| summarize 
    calls = count(),
    total_tokens = sum(toint(customDimensions["gen_ai.usage.total_tokens"]))
  by user_Id
| order by total_tokens desc
```

### Uso por Unidad de Negocio

```kusto
traces
| where name == "gen_ai.agent.invoke"
| summarize 
    calls = count(),
    avg_latency = avg(duration)
  by tostring(customDimensions["biz.unit"])
```

### Usuarios más Activos por Aplicación

```kusto
traces
| where name == "gen_ai.agent.invoke"
| summarize calls = count() by 
    user_Id, 
    tostring(customDimensions["service.name"])
| order by calls desc
```

---

## Ejemplo Completo: Chainlit

```python
# test_chainlit/app.py

# Identidad configurada
IDENTITY = {
    "enduser_id": "carlosperez@bcp.com.pe",
    "service_name": "chainlit_local",
    "project_solution": "system_agent",
    "biz_unit": "credicorp",
    "biz_domain": "ia_corporative",
    "biz_subdomain": "aias",
}

@cl.on_message
async def on_message(message: cl.Message):
    # Pasar identidad en la llamada MCP
    result = await session.call_tool(
        "send_message",
        {
            "message": message.content,
            "conversation_id": conversation_id,
            **IDENTITY,  # Spread de toda la identidad
        }
    )
```

---

## Siguiente Paso

- [Atributos](attributes.md) - Lista completa de métricas
- [Ejemplos](examples.md) - Patrones de uso completos
