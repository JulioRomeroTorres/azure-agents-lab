"""
Tool: search_templates
Busca plantillas en Azure AI Search.
"""
import json
import threading
from typing import Dict, List, Optional

import httpx

import config

# Cache thread-safe por conversation_id
_cache_lock = threading.Lock()
_cache: Dict[str, Dict[str, str]] = {}


def search_templates(query: str, conversation_id: str = None) -> str:
    """
    Busca plantillas en Azure AI Search.
    
    Cachea el body_content del resultado con mayor score.
    Retorna solo doc_id y variable_definitions al LLM.
    """
    results = _search_in_azure(query, conversation_id)
    return json.dumps(results, ensure_ascii=False)


def _search_in_azure(query: str, conversation_id: str = None) -> List[dict]:
    """Búsqueda en Azure AI Search."""
    url = f"{config.AI_SEARCH_ENDPOINT}/indexes/{config.AI_SEARCH_INDEX}/docs/search"
    
    try:
        response = httpx.post(
            url,
            params={"api-version": "2024-07-01"},
            headers={
                "api-key": config.AI_SEARCH_API_KEY,
                "Content-Type": "application/json",
            },
            json={
                "search": query,
                "top": 3,
                "select": "doc_id,title,body_content,variable_definitions",
            },
            timeout=30.0,
        )
        
        if response.status_code != 200:
            return [{"error": f"Error en búsqueda: {response.status_code}"}]
        
        docs = response.json().get("value", [])
        
        if not docs:
            return []
        
        # Cachear el template con mayor score
        top_doc = docs[0]
        doc_id = top_doc.get("doc_id")
        body_content = top_doc.get("body_content", "")
        
        if doc_id and body_content and conversation_id:
            _store_cache(conversation_id, doc_id, body_content)
        
        # Retornar solo metadata
        return [
            {
                "doc_id": doc.get("doc_id"),
                "title": doc.get("title", ""),
                "variable_definitions": doc.get("variable_definitions", ""),
            }
            for doc in docs
        ]
        
    except Exception as e:
        return [{"error": str(e)}]


def _store_cache(conversation_id: str, doc_id: str, body: str) -> None:
    """Almacena body en cache."""
    with _cache_lock:
        _cache[conversation_id] = {"doc_id": doc_id, "body": body}


def get_cached_body(doc_id: str, conversation_id: str = None) -> Optional[str]:
    """Obtiene el body cacheado."""
    with _cache_lock:
        if conversation_id and conversation_id in _cache:
            cached = _cache[conversation_id]
            if cached.get("doc_id") == doc_id:
                return cached.get("body")
        
        for conv_cache in _cache.values():
            if conv_cache.get("doc_id") == doc_id:
                return conv_cache.get("body")
    
    return None


def clear_cache(conversation_id: str = None) -> None:
    """Limpia el cache."""
    with _cache_lock:
        if conversation_id:
            _cache.pop(conversation_id, None)
        else:
            _cache.clear()
