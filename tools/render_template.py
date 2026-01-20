"""
Tool: render_template
Renderiza plantillas reemplazando variables.
"""
import json

from tools.search_templates import get_cached_body


def render_template(doc_id: str, variables_json: str, conversation_id: str = None) -> str:
    """
    Renderiza una plantilla reemplazando variables {{variable}}.
    
    Obtiene el body del cache de search_templates.
    """
    body_content = get_cached_body(doc_id, conversation_id)
    
    if not body_content:
        return json.dumps({
            "error": f"Template '{doc_id}' no encontrado en cache. "
                     "Ejecuta search_templates primero."
        })
    
    # Parsear variables
    try:
        variables = json.loads(variables_json) if variables_json else {}
    except json.JSONDecodeError:
        variables = {}
    
    # Reemplazar {{variable}}
    result = body_content
    for key, value in variables.items():
        if value:
            result = result.replace(f"{{{{{key}}}}}", str(value))
    
    return result
