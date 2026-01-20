"""
Configuración centralizada del proyecto Foundry.
"""
import os
## Despliegue app service env de app
try:
    from dotenv import load_dotenv
    load_dotenv()
except:
    pass

# Credenciales del Service Principal
AZURE_TENANT_ID = os.environ.get("AZURE_TENANT_ID")
AZURE_CLIENT_ID = os.environ.get("AZURE_CLIENT_ID")
AZURE_CLIENT_SECRET = os.environ.get("AZURE_CLIENT_SECRET")

# Configuración del Proyecto Foundry
ENDPOINT = os.environ.get("ENDPOINT")
MODEL_DEPLOYMENT = os.environ.get("MODEL_DEPLOYMENT")
AGENT_NAME = os.environ.get("AGENT_NAME")

# Azure AI Search
AI_SEARCH_ENDPOINT = os.environ.get("AI_SEARCH_ENDPOINT")
AI_SEARCH_API_KEY = os.environ.get("AI_SEARCH_API_KEY")
AI_SEARCH_INDEX = os.environ.get("AI_SEARCH_INDEX")

# Telemetría
# TELEMETRY_MODE: "local" | "cloud" | "disabled"
TELEMETRY_MODE = os.environ.get("TELEMETRY_MODE")
TELEMETRY_SERVICE_NAME = os.environ.get("TELEMETRY_SERVICE_NAME")
TELEMETRY_SERVICE_VERSION = os.environ.get("TELEMETRY_SERVICE_VERSION")

# Application Insights (para mode="cloud")
APPINSIGHTS_CONNECTION_STRING = os.environ.get("APPINSIGHTS_CONNECTION_STRING")

# MCP Server Security
# MCP_ALLOW_ALL_HOSTS: "true" permite cualquier host (acceso global)
# MCP_ALLOWED_HOSTS: hosts específicos separados por coma
MCP_ALLOW_ALL_HOSTS = os.environ.get("MCP_ALLOW_ALL_HOSTS")
MCP_ALLOWED_HOSTS = os.environ.get("MCP_ALLOWED_HOSTS")
