"""
Registro de tools disponibles para el agente.
"""
from tools.search_templates import search_templates, clear_cache
from tools.render_template import render_template

REGISTRY = {
    "search_templates": search_templates,
    "render_template": render_template,
}

__all__ = ["REGISTRY", "search_templates", "render_template", "clear_cache"]
