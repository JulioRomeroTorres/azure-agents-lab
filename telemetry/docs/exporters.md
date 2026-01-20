# Exporters

Configuración de destinos para los traces capturados.

---

## Resumen

| Exporter | Uso | Destino |
|----------|-----|---------|
| Local | Desarrollo | Archivos JSON en filesystem |
| Application Insights | Producción | Azure Monitor |

---

## Local (Desarrollo)

Exporta traces a archivos JSON en el filesystem para inspección durante desarrollo.

### Configuración

```python
from telemetry import auto_instrument

auto_instrument("my-agent", local_export=True)
```

### Ubicación de Archivos

```
data_export/
└── traces/
    ├── 20d1fc8f31212c0e7b0fbb2cbd6b8b21.json
    ├── 3a5b2c1d4e6f7890abcdef1234567890.json
    └── ...
```

Cada archivo contiene todos los spans de un trace (identificado por `trace_id`).

### Formato de Archivo

```json
[
  {
    "trace_id": "20d1fc8f31212c0e7b0fbb2cbd6b8b21",
    "span_id": "b60ea558f48f5107",
    "parent_span_id": "d83f17523164e858",
    "name": "gen_ai.llm.response",
    "start_time": 1767824292026551000,
    "end_time": 1767824292026595000,
    "duration_ns": 44000,
    "status": {
      "code": "OK",
      "description": null
    },
    "attributes": {
      "enduser.id": "user@company.com",
      "gen_ai.response.type": "function_call",
      "gen_ai.usage.input_tokens": 504,
      "gen_ai.usage.output_tokens": 16
    },
    "events": []
  }
]
```

### Casos de Uso

- ✅ Desarrollo local
- ✅ Debugging de spans
- ✅ Tests automatizados
- ✅ Prototipado

### Ver Traces

```bash
# Ver último trace
cat data_export/traces/*.json | jq .

# Ver un trace específico
cat data_export/traces/20d1fc8f31212c0e7b0fbb2cbd6b8b21.json | jq .

# Ver solo spans de tool.call
cat data_export/traces/*.json | jq '.[] | select(.name == "gen_ai.tool.call")'

# Ver atributos de identidad
cat data_export/traces/*.json | jq '.[] | .attributes["enduser.id"]'
```

### Limpiar Traces

```bash
rm -f data_export/traces/*.json
```

---

## Application Insights (Producción)

Exporta traces a Azure Monitor Application Insights para monitoreo en producción.

### Configuración

```python
from telemetry import auto_instrument

auto_instrument(
    "my-agent",
    connection_string="InstrumentationKey=...;IngestionEndpoint=..."
)
```

### Obtener Connection String

1. Azure Portal → Application Insights
2. Overview → Connection String
3. Copiar valor completo

### Formato del Connection String

```
InstrumentationKey=269c89db-...;IngestionEndpoint=https://eastus2-3.in.applicationinsights.azure.com/;LiveEndpoint=https://eastus2.livediagnostics.monitor.azure.com/
```

### Visualización en Azure Portal

#### Transaction Search

1. Application Insights → Transaction search
2. Filtrar por `Request` o `Dependency`
3. Click en un trace para ver jerarquía de spans

#### Application Map

1. Application Insights → Application Map
2. Ver dependencias entre componentes
3. Click en nodos para ver métricas

#### Performance

1. Application Insights → Performance
2. Ver latencias y throughput
3. Identificar cuellos de botella

### Queries KQL

#### Uso de Tokens por Día

```kusto
traces
| where name == "gen_ai.agent.invoke"
| summarize 
    calls = count(),
    total_input = sum(toint(customDimensions["gen_ai.usage.input_tokens"])),
    total_output = sum(toint(customDimensions["gen_ai.usage.output_tokens"]))
  by bin(timestamp, 1d)
| order by timestamp desc
```

#### Latencia por Tool

```kusto
traces
| where name == "gen_ai.tool.call"
| summarize 
    avg_ms = avg(todouble(customDimensions["duration_ms"])),
    p95_ms = percentile(todouble(customDimensions["duration_ms"]), 95)
  by tostring(customDimensions["gen_ai.tool.name"])
```

#### Uso por Usuario

```kusto
traces
| where name == "gen_ai.agent.invoke"
| summarize 
    calls = count(),
    total_tokens = sum(toint(customDimensions["gen_ai.usage.total_tokens"]))
  by user_Id
| order by total_tokens desc
| take 10
```

#### Errores

```kusto
traces
| where name contains "gen_ai"
| where customDimensions["error"] == "true"
| project timestamp, name, customDimensions
| order by timestamp desc
```

---

## Cambio Dinámico (Local ↔ Cloud)

Usa variables de entorno para cambiar entre exporters sin modificar código:

### config.py

```python
import os

TELEMETRY_MODE = os.environ.get("TELEMETRY_MODE", "local")
TELEMETRY_SERVICE_NAME = os.environ.get("TELEMETRY_SERVICE_NAME", "my-agent")
APPINSIGHTS_CONNECTION_STRING = os.environ.get("APPINSIGHTS_CONNECTION_STRING")
```

### main.py

```python
import config
from telemetry import auto_instrument

if config.TELEMETRY_MODE == "local":
    auto_instrument(config.TELEMETRY_SERVICE_NAME, local_export=True)
elif config.TELEMETRY_MODE == "cloud":
    auto_instrument(
        config.TELEMETRY_SERVICE_NAME,
        connection_string=config.APPINSIGHTS_CONNECTION_STRING
    )
# else: disabled - no telemetry
```

### Ejecutar

```bash
# Desarrollo (local)
TELEMETRY_MODE=local python -m mcp_server.server

# Producción (cloud)
TELEMETRY_MODE=cloud python -m mcp_server.server

# Sin telemetría
TELEMETRY_MODE=disabled python -m mcp_server.server
```

---

## Consideraciones

### Latencia

| Exporter | Overhead |
|----------|----------|
| Local | ~1-2ms por trace (I/O filesystem) |
| App Insights | ~5-10ms (batch async) |

### Volumen

| Exporter | Límite |
|----------|--------|
| Local | Espacio en disco |
| App Insights | 500MB/día gratis, luego costo |

### Seguridad

| Exporter | Datos Sensibles |
|----------|-----------------|
| Local | Revisar permisos de `data_export/` |
| App Insights | No enviar PII en atributos |

---

## Siguiente Paso

- [Arquitectura](architecture.md) - Diseño interno
- [Ejemplos](examples.md) - Patrones de uso
