import json
import requests
import datetime
from pathlib import Path
from dotenv import load_dotenv
from tzlocal import get_localzone_name
from fastapi.middleware.cors import CORSMiddleware

from agno.agent import Agent
from agno.tools import tool
from agno.db.sqlite import SqliteDb
from agno.knowledge.knowledge import Knowledge
from agno.vectordb.lancedb import LanceDb
from agno.tools.googlecalendar import GoogleCalendarTools
from agno.os import AgentOS

# IMPORTANTE: Groq para Inteligência e SentenceTransformer para Processamento Local
from agno.models.groq import Groq
from agno.knowledge.embedder.sentence_transformer import SentenceTransformerEmbedder

load_dotenv()

# Instância única do modelo para evitar múltiplas chamadas
GROQ_MODEL = Groq(id="llama-3.3-70b-versatile")

@tool
def search_datajud_api(tribunal: str, process_number: str) -> str:
    """Busca informações de um processo judicial na API pública do DataJud (CNJ)."""
    url = f"https://api-publica.datajud.cnj.jus.br/api_publica_{tribunal}/_search"
    payload = {"query": {"match": {"numeroProcesso": process_number}}}
    headers = {
        "Authorization": "APIKey cDZHYzlZa0JadVREZDJCendQbXY6SkJlTzNjLV9TRENyQk1RdnFKZGRQdw==",
        "Content-Type": "application/json"
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        return json.dumps({"error": str(e)})

class JuriAI:
    VECTOR_DB_TABLE = "documentos_juridicos"
    VECTOR_DB_URI = "lancedb"
    MEMORY_DB_FILE = "db.sqlite3"
    MEMORY_TABLE = "juri_memory_table"
    
    # Configurado para rodar localmente (Resolve o erro 401)
    knowledge = Knowledge(
        vector_db=LanceDb(
            table_name=VECTOR_DB_TABLE,
            uri=VECTOR_DB_URI,
            embedder=SentenceTransformerEmbedder(id="sentence-transformers/all-MiniLM-L6-v2")
        ),
    )

    @classmethod
    def build_agent(cls, knowledge_filters: dict = {}) -> Agent:
        return Agent(
            name="Assistente Jurídico Virtual",
            model=GROQ_MODEL,
            tools=[search_datajud_api], 
            instructions=["Você é um advogado especialista."],
            db=SqliteDb(db_file=cls.MEMORY_DB_FILE, memory_table=cls.MEMORY_TABLE),
            knowledge=cls.knowledge,
            search_knowledge=True,
            add_datetime_to_context=True,
            markdown=True
        )

class SecretariaAI:
    CREDENTIALS_PATH = Path(__file__).parent / "client_secret_850364294536-n0snuu77gar2k1reh738vfa2p5jqv7nd.apps.googleusercontent.com.json"
    VECTOR_DB_TABLE = "empresa_vendas"
    VECTOR_DB_URI = "lancedb"
    MEMORY_DB_FILE = "db.sqlite3"
    MEMORY_TABLE = "secretaria_memory_table"
    
    knowledge = Knowledge(
        vector_db=LanceDb(
            table_name=VECTOR_DB_TABLE,
            uri=VECTOR_DB_URI,
            embedder=SentenceTransformerEmbedder(id="sentence-transformers/all-MiniLM-L6-v2")
        ),
    )
    
    @classmethod
    def build_agent(cls, knowledge_filters: dict = {}, session_id: int = 1) -> Agent:
        return Agent(
            name="Secretaria Virtual",
            model=GROQ_MODEL,
            tools=[GoogleCalendarTools(credentials_path=str(cls.CREDENTIALS_PATH), allow_update=True)],
            instructions=[f"Secretária virtual."],
            db=SqliteDb(db_file=cls.MEMORY_DB_FILE, memory_table=cls.MEMORY_TABLE),
            knowledge=cls.knowledge,
            search_knowledge=True,
            session_id=session_id,
            add_history_to_context=True,
            num_history_runs=5,
            add_datetime_to_context=True,
            markdown=True
        )

# Agente Principal
agent = Agent(
    model=GROQ_MODEL,
    instructions=["Scheduling assistant."],
    add_datetime_to_context=True,
)

agent_os = AgentOS(agents=[agent])
app = agent_os.get_app()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)