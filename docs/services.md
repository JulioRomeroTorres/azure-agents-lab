# Servicios

Capa de lógica de negocio que interactúa con Azure AI Foundry.

## Ubicación

```
services/
├── __init__.py
├── agent_client.py     # Cliente del agente
└── conversation.py     # Gestión de conversaciones
```

## AgentClient

Cliente que envía mensajes al agente de Foundry y procesa las respuestas.

### Uso

```python
from services import AgentClient

client = AgentClient()
response = client.send("conv_123", "Necesito una plantilla de vacaciones")
```

### Funcionamiento Interno

1. Envía el mensaje al agente via `responses.create()`
2. Si el agente solicita herramientas (function_call), las ejecuta
3. Retorna los resultados al agente
4. Repite hasta obtener una respuesta de texto

### Configuración

El cliente usa las siguientes variables de `config.py`:

- `ENDPOINT` - URL del proyecto Foundry
- `AGENT_NAME` - Nombre del agente
- `MODEL_DEPLOYMENT` - Modelo a usar

## ConversationManager

Gestiona la creación de conversaciones en Foundry.

### Uso

```python
from services import ConversationManager

manager = ConversationManager()
conv_id = manager.create()  # "conv_abc123..."
```

### Funcionamiento

Crea una nueva conversación en el proyecto Foundry y retorna su ID para mantener el contexto entre mensajes.
