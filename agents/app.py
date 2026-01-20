"""
Script para crear/actualizar el agente en Azure AI Foundry.
Arquitectura 100% FunctionTool para garantizar inmutabilidad de templates.
"""
import json
import sys
from pathlib import Path

import yaml
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition, FunctionTool

# Agregar directorio padre al path para importar config
sys.path.insert(0, str(Path(__file__).parent.parent))
import config


def load_prompty(file_path: Path) -> tuple[str, float, float]:
    """Carga instrucciones y parámetros desde archivo .prompty."""
    content = file_path.read_text(encoding='utf-8')
    parts = content.split('---')
    
    if len(parts) >= 3:
        cfg = yaml.safe_load(parts[1])
        instructions = parts[2].strip()
        params = cfg.get('model', {}).get('parameters', {})
        return instructions, params.get('temperature', 0.7), params.get('top_p', 0.9)
    
    return content, 0.7, 0.9


def load_function_tools(file_path: Path) -> list[FunctionTool]:
    """Carga definiciones de FunctionTools desde archivo JSON."""
    definitions = json.loads(file_path.read_text(encoding='utf-8'))
    return [FunctionTool(**tool) for tool in definitions]


def main():
    agents_dir = Path(__file__).parent
    
    # Cargar configuración
    instructions, temperature, top_p = load_prompty(agents_dir / 'agent_instructions.prompty')
    function_tools = load_function_tools(agents_dir / 'tools_definitions.json')
    
    # Crear cliente
    client = AIProjectClient(
        endpoint=config.ENDPOINT,
        credential=DefaultAzureCredential(),
    )
    
    # Crear versión del agente (solo FunctionTools)
    agent = client.agents.create_version(
        agent_name=config.AGENT_NAME,
        definition=PromptAgentDefinition(
            model=config.MODEL_DEPLOYMENT,
            instructions=instructions,
            temperature=temperature,
            top_p=top_p,
            tools=function_tools,
        ),
    )
    
    print(f"✅ Agente creado: {agent.name} (v{agent.version})")
    print(f"   Modelo: {config.MODEL_DEPLOYMENT}")
    print(f"   Temperature: {temperature}, Top_p: {top_p}")
    print(f"   Tools:")
    for t in function_tools:
        print(f"     - FunctionTool: {t['name']}")


if __name__ == "__main__":
    main()
