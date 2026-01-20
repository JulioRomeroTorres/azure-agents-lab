"""
Gestión de conversaciones con agentes.
"""
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

import config


class ConversationManager:
    """
    Gestiona la creación y acceso a conversaciones.
    
    Permite crear nuevas conversaciones o continuar con existentes.
    """
    
    def __init__(self):
        self._project = AIProjectClient(
            endpoint=config.ENDPOINT,
            credential=DefaultAzureCredential(),
        )
        self._openai = self._project.get_openai_client()
    
    def create(self) -> str:
        """
        Crea una nueva conversación.
        
        Returns:
            ID de la conversación creada.
        """
        conversation = self._openai.conversations.create()
        return conversation.id
    
    def get_or_create(self, conversation_id: str | None = None) -> str:
        """
        Obtiene un ID de conversación existente o crea uno nuevo.
        
        Args:
            conversation_id: ID existente (opcional).
            
        Returns:
            ID de conversación válido.
        """
        if conversation_id:
            return conversation_id
        return self.create()
