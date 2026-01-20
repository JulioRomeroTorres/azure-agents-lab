# Herramientas del Agente

Funciones que el agente puede invocar para interactuar con sistemas externos.

## Ubicación

```
tools/
├── __init__.py            # Registry de herramientas
├── search_templates.py    # Búsqueda en Azure AI Search
└── render_template.py     # Renderizado de plantillas
```

## search_templates

Busca plantillas de documentos en Azure AI Search.

### Parámetros

| Nombre | Tipo | Descripción |
|--------|------|-------------|
| `query` | string | Consulta de búsqueda |
| `conversation_id` | string | ID de conversación (para cache) |

### Respuesta

```json
[
  {
    "doc_id": "abc123",
    "title": "Solicitud de Vacaciones",
    "variable_definitions": "- nombre_supervisor: Nombre del jefe..."
  }
]
```

### Cache

La herramienta cachea automáticamente el `body_content` de la plantilla con mayor score para evitar refetch en `render_template`.

## render_template

Renderiza una plantilla reemplazando variables con valores proporcionados.

### Parámetros

| Nombre | Tipo | Descripción |
|--------|------|-------------|
| `doc_id` | string | ID del documento a renderizar |
| `variables_json` | string | JSON con las variables: `{"nombre": "Juan"}` |
| `conversation_id` | string | ID de conversación (para acceder al cache) |

### Respuesta

Retorna el documento renderizado con las variables reemplazadas.

### Variables

Las plantillas usan la sintaxis `{{variable_name}}` que se reemplaza con los valores proporcionados.

## Registry

Todas las herramientas se registran automáticamente en `tools/__init__.py`:

```python
from tools import REGISTRY

# REGISTRY = {
#     "search_templates": search_templates,
#     "render_template": render_template,
# }
```
