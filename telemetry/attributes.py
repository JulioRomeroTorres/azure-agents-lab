"""
OpenTelemetry Semantic Conventions for Foundry Agent Service.

Constantes estandarizadas basadas en:
- OpenTelemetry GenAI Semantic Conventions
- Microsoft Foundry Agent Tracing Extensions
"""

# === Agent ===
AGENT_NAME = "gen_ai.agent.name"
AGENT_VERSION = "gen_ai.agent.version"
AGENT_TYPE = "gen_ai.agent.type"  # single, orchestrator, worker

# === Model ===
REQUEST_MODEL = "gen_ai.request.model"
RESPONSE_MODEL = "gen_ai.response.model"

# === Conversation/Thread ===
CONVERSATION_ID = "gen_ai.conversation.id"
THREAD_ID = "gen_ai.thread.id"
RUN_ID = "gen_ai.run.id"

# === Messages ===
MESSAGE_ROLE = "gen_ai.message.role"  # user, assistant, system, tool
MESSAGE_CONTENT = "gen_ai.message.content"
USER_INPUT = "gen_ai.user.input"
RESPONSE_CONTENT = "gen_ai.response.content"
RESPONSE_FINISH_REASON = "gen_ai.response.finish_reason"  # stop, tool_calls

# === Token Usage ===
USAGE_INPUT_TOKENS = "gen_ai.usage.input_tokens"
USAGE_OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
USAGE_TOTAL_TOKENS = "gen_ai.usage.total_tokens"
USAGE_CACHED_TOKENS = "gen_ai.usage.cached_tokens"
USAGE_REASONING_TOKENS = "gen_ai.usage.reasoning_tokens"

# === Response ===
RESPONSE_ID = "gen_ai.response.id"

# === Tool Calls ===
TOOL_NAME = "gen_ai.tool.name"
TOOL_CALL_ID = "gen_ai.tool.call_id"
TOOL_ARGUMENTS = "gen_ai.tool.arguments"
TOOL_RESULT = "gen_ai.tool.result"
TOOL_ERROR = "gen_ai.tool.error"

# === Timing ===
TIMESTAMP_START = "timestamp.start"
TIMESTAMP_END = "timestamp.end"
DURATION_MS = "duration_ms"

# === Knowledge/RAG ===
RETRIEVAL_SOURCE = "gen_ai.retrieval.source"
RETRIEVAL_QUERY = "gen_ai.retrieval.query"
RETRIEVAL_TOP_K = "gen_ai.retrieval.top_k"
RETRIEVAL_DOC_IDS = "gen_ai.retrieval.doc_ids"

# === Multi-Agent / A2A ===
WORKFLOW_NAME = "gen_ai.workflow.name"
WORKFLOW_STEP = "gen_ai.workflow.step"
AGENT_PARENT = "gen_ai.agent.parent"
AGENT_CHILD = "gen_ai.agent.child"

# === Errors ===
ERROR = "error"
ERROR_TYPE = "error.type"
ERROR_MESSAGE = "error.message"

# === Span Names ===
SPAN_AGENT_INVOKE = "gen_ai.agent.invoke"
SPAN_LLM_CALL = "gen_ai.llm.call"
SPAN_TOOL_CALL = "gen_ai.tool.call"
SPAN_RETRIEVAL = "gen_ai.retrieval"
SPAN_AGENT_DELEGATE = "gen_ai.agent.delegate"

# === Identity / Context (OTel Standard) ===
ENDUSER_ID = "enduser.id"  # Usuario persona
SERVICE_NAME = "service.name"  # Usuario aplicación que consume el agente

# === Business Context (Custom) ===
PROJECT_SOLUTION = "project.solution.name"  # Solución madre
BIZ_UNIT = "biz.unit"  # Unidad de negocio / Centro de costos
BIZ_DOMAIN = "biz.domain"  # Dominio lógico
BIZ_SUBDOMAIN = "biz.subdomain"  # Subdominio
