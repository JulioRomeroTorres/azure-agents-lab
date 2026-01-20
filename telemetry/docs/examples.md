# Ejemplos

Patrones de uso completos y probados.

---

## Ejemplo 1: Agente Básico con Tools

El caso más común: un agente que usa tools.

### Estructura

```
my_project/
├── config.py
├── mcp_server/
│   └── server.py
├── services/
│   └── agent_client.py
├── tools/
│   ├── search_templates.py
│   └── render_template.py
└── telemetry/
```

### config.py

```python
import os
from dotenv import load_dotenv

load_dotenv()

TELEMETRY_MODE = os.environ.get("TELEMETRY_MODE", "local")
TELEMETRY_SERVICE_NAME = os.environ.get("TELEMETRY_SERVICE_NAME", "drafting-agent")
TELEMETRY_SERVICE_VERSION = os.environ.get("TELEMETRY_SERVICE_VERSION", "1.0.0")
APPINSIGHTS_CONNECTION_STRING = os.environ.get("APPINSIGHTS_CONNECTION_STRING")

AGENT_NAME = os.environ.get("AGENT_NAME", "drafting-agent")
MODEL_DEPLOYMENT = os.environ.get("MODEL_DEPLOYMENT", "gpt-4.1-mini")
```

### mcp_server/server.py

```python
import config
from telemetry import auto_instrument
from telemetry.context import identity_context

# Inicializar telemetría PRIMERO
if config.TELEMETRY_MODE == "cloud":
    auto_instrument(
        config.TELEMETRY_SERVICE_NAME,
        connection_string=config.APPINSIGHTS_CONNECTION_STRING,
    )
elif config.TELEMETRY_MODE == "local":
    auto_instrument(config.TELEMETRY_SERVICE_NAME, local_export=True)

# Después importar servicios
from services import AgentClient, ConversationManager
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("drafting-agent")

@mcp.tool()
def send_message(
    message: str,
    conversation_id: str = None,
    enduser_id: str = None,
    service_name: str = None,
    biz_unit: str = None,
) -> dict:
    client = AgentClient()
    manager = ConversationManager()
    
    if not conversation_id:
        conversation_id = manager.create()
    
    # Ejecutar con contexto de identidad
    with identity_context(
        enduser_id=enduser_id,
        service_name=service_name,
        biz_unit=biz_unit,
    ):
        response = client.send(conversation_id, message)
    
    return {"conversation_id": conversation_id, "response": response}
```

### services/agent_client.py

```python
from telemetry import trace_agent
from telemetry.context import add_response_metadata
import config

class AgentClient:
    def __init__(self):
        self._openai = get_openai_client()
    
    @trace_agent(agent_name=config.AGENT_NAME, model=config.MODEL_DEPLOYMENT)
    def send(self, conversation_id: str, message: str) -> str:
        response = self._call_agent(conversation_id, message)
        return self._process_response(conversation_id, response)
    
    def _call_agent(self, conversation_id, input_data):
        response = self._openai.responses.create(
            conversation=conversation_id,
            input=input_data,
            extra_body={"agent": {"name": config.AGENT_NAME, "type": "agent_reference"}},
        )
        add_response_metadata(response)  # Captura tokens
        return response
```

### tools/search_templates.py

```python
from telemetry import trace_tool, trace_retrieval
import httpx

@trace_tool
def search_templates(query: str, conversation_id: str = None) -> str:
    results = _search_in_azure(query)
    return json.dumps(results)

@trace_retrieval("azure_ai_search")
def _search_in_azure(query: str) -> list:
    response = httpx.post(
        f"{AI_SEARCH_ENDPOINT}/indexes/{AI_SEARCH_INDEX}/docs/search",
        json={"search": query, "top": 3}
    )
    return response.json().get("value", [])
```

### Resultado

```
gen_ai.agent.invoke (4500ms)
│   gen_ai.agent.name: drafting-agent
│   gen_ai.usage.input_tokens: 2560
│   gen_ai.usage.output_tokens: 262
│   enduser.id: user@company.com
│   biz.unit: recursos_humanos
│
├── gen_ai.llm.response
│   gen_ai.response.type: function_call
│   gen_ai.usage.input_tokens: 500
│
├── gen_ai.tool.call
│   gen_ai.tool.name: search_templates
│   │
│   └── gen_ai.retrieval
│       gen_ai.retrieval.source: azure_ai_search
│       gen_ai.retrieval.doc_ids: ["doc123"]
│
└── gen_ai.llm.response
    gen_ai.response.type: message
    gen_ai.usage.input_tokens: 2060
```

---

## Ejemplo 2: Multi-Agent (Orquestador)

Agente que delega a agentes especializados.

```python
from telemetry import trace_agent, trace_a2a

class OrchestratorClient:
    @trace_agent(agent_name="orchestrator", model="gpt-4.1-mini")
    def process(self, conversation_id: str, message: str) -> str:
        # Analizar intención
        intent = self._analyze_intent(message)
        
        if intent == "legal":
            return self._delegate("legal-agent", message)
        elif intent == "hr":
            return self._delegate("hr-agent", message)
        else:
            return self._handle_general(message)
    
    @trace_a2a(parent_agent="orchestrator")
    def _delegate(self, agent_name: str, task: str) -> str:
        specialist = SpecialistClient(agent_name)
        return specialist.process(task)
```

### Resultado

```
gen_ai.agent.invoke (orchestrator)
│
├── gen_ai.llm.response (analizar intención)
│
└── gen_ai.agent.delegate
    │   gen_ai.agent.parent: orchestrator
    │   gen_ai.agent.child: legal-agent
    │
    └── gen_ai.agent.invoke (legal-agent)
        └── gen_ai.llm.response
```

---

## Ejemplo 3: Workflow de Procesamiento

Múltiples pasos en un workflow.

```python
from telemetry import trace_workflow

@trace_workflow("document_processing")
def extract_text(document, step: int = 1):
    """Paso 1: Extraer texto del documento."""
    return {"text": ocr_service.extract(document)}

@trace_workflow("document_processing")
def classify_document(data, step: int = 2):
    """Paso 2: Clasificar el documento."""
    return {"type": classifier.predict(data["text"])}

@trace_workflow("document_processing")
def process_by_type(data, step: int = 3):
    """Paso 3: Procesar según tipo."""
    if data["type"] == "invoice":
        return extract_invoice_data(data)
    return data

# Ejecución
result = extract_text(document, step=1)
result = classify_document(result, step=2)
result = process_by_type(result, step=3)
```

### Resultado

```
gen_ai.workflow.step (extract_text)
│   gen_ai.workflow.name: document_processing
│   gen_ai.workflow.step: 1
│
gen_ai.workflow.step (classify_document)
│   gen_ai.workflow.name: document_processing
│   gen_ai.workflow.step: 2
│
gen_ai.workflow.step (process_by_type)
    gen_ai.workflow.name: document_processing
    gen_ai.workflow.step: 3
```

---

## Ejemplo 4: Cliente Chainlit con Identidad

UI que pasa identidad en cada llamada.

```python
# test_chainlit/app.py
import chainlit as cl
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_SERVER_URL = "http://localhost:8000/mcp"

# Identidad del usuario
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
    conversation_id = cl.user_session.get("conversation_id")
    
    async with streamablehttp_client(MCP_SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            result = await session.call_tool(
                "send_message",
                {
                    "message": message.content,
                    "conversation_id": conversation_id,
                    **IDENTITY,  # Spread de identidad
                }
            )
```

---

## Ejemplo 5: Test Automatizado

Verificar que telemetría funciona correctamente.

```python
import json
import glob
from pathlib import Path

def test_telemetry_captures_tokens():
    """Verifica que se capturen tokens en el trace."""
    # Limpiar traces previos
    for f in glob.glob("data_export/traces/*.json"):
        Path(f).unlink()
    
    # Ejecutar operación
    client = AgentClient()
    with identity_context(enduser_id="test@test.com"):
        response = client.send("conv_test", "Hola")
    
    # Leer trace generado
    trace_files = glob.glob("data_export/traces/*.json")
    assert len(trace_files) == 1
    
    with open(trace_files[0]) as f:
        spans = json.load(f)
    
    # Verificar span de agente
    agent_span = next(s for s in spans if s["name"] == "gen_ai.agent.invoke")
    assert agent_span["attributes"]["gen_ai.usage.input_tokens"] > 0
    assert agent_span["attributes"]["enduser.id"] == "test@test.com"
    
    # Verificar span de LLM
    llm_spans = [s for s in spans if s["name"] == "gen_ai.llm.response"]
    assert len(llm_spans) >= 1
```

---

## Ejemplo 6: Debugging con Traces Locales

Inspeccionar traces para debugging.

```bash
# Ver estructura del último trace
cat data_export/traces/*.json | jq '.[0]'

# Ver todos los nombres de spans
cat data_export/traces/*.json | jq '.[].name'

# Ver tokens por llamada LLM
cat data_export/traces/*.json | jq '
  .[] | 
  select(.name == "gen_ai.llm.response") | 
  {
    type: .attributes["gen_ai.response.type"],
    input: .attributes["gen_ai.usage.input_tokens"],
    output: .attributes["gen_ai.usage.output_tokens"]
  }
'

# Ver identidad en spans
cat data_export/traces/*.json | jq '
  .[] | 
  {
    name: .name,
    user: .attributes["enduser.id"],
    service: .attributes["service.name"]
  }
'

# Calcular duración en ms
cat data_export/traces/*.json | jq '
  .[] | 
  {
    name: .name,
    duration_ms: (.duration_ns / 1000000)
  }
'
```

---

## Siguiente Paso

- [README](../README.md) - Volver al inicio
- [Guía de Inicio](getting_started.md) - Si aún no has configurado
