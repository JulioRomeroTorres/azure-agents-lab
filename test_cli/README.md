# CLI Test Client para Drafting Agent

Cliente de línea de comandos para interactuar con el servidor MCP.

## Uso

```bash
# Conectar a localhost (desarrollo)
python cli.py

# Conectar a Azure App Service (producción)
python cli.py --remote

# Conectar a URL personalizada
python cli.py --url http://mi-servidor.com/mcp
```

## Requisitos

```bash
pip install mcp httpx
```

## Comandos en la Sesión

| Comando | Descripción |
|---------|-------------|
| `/quit`, `/exit` | Salir del CLI |
| `/new` | Crear nueva conversación |
| `/clear` | Limpiar pantalla |

## Ejemplo de Sesión

```
============================================================
  🤖 Drafting Agent CLI
============================================================
  Servidor: http://localhost:8000/mcp
------------------------------------------------------------
  Comandos:
    /quit, /exit  - Salir
    /new          - Nueva conversación
    /clear        - Limpiar pantalla
------------------------------------------------------------

Conectando al servidor...
✅ Conversación creada: conv_abc123...

👤 Tú: Necesito una plantilla de vacaciones
🤖 Agente: He encontrado la plantilla de solicitud de vacaciones...

👤 Tú: /quit
👋 ¡Hasta luego!
```

## Configuración de URLs

Las URLs se configuran en `cli.py`:

```python
LOCAL_URL = "http://localhost:8000/mcp"
REMOTE_URL = "https://tu-app.azurewebsites.net/mcp"
```
