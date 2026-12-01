"""Configurações da API.

Os valores de ambiente vêm do arquivo backend/.env, carregado pelo uv ao iniciar o
servidor (`uv run --env-file .env ...`).
"""

import os

# Limites de entrada (PRD, RF01 a RF03)
MIN_CARACTERES_VAGA = 100
MAX_CARACTERES_VAGA = 6000
MIN_CARACTERES_CURRICULO = 50
LIMITE_ARQUIVO_BYTES = 5 * 1024 * 1024  # 5 MB

# Provedores de IA
CHAVE_API_GROQ = os.getenv("CHAVE_API_GROQ", "")
MODELO_GROQ = os.getenv("MODELO_GROQ", "openai/gpt-oss-20b")
URL_GROQ = "https://api.groq.com/openai/v1"
URL_OLLAMA = os.getenv("URL_OLLAMA", "http://localhost:11434/v1")
MODELO_OLLAMA = os.getenv("MODELO_OLLAMA", "llama3.2:3b")

# Motor de IA
TEMPERATURA_IA = 0.1
ESFORCO_RACIOCINIO_GROQ = "low"  # modelos gpt-oss: low, medium ou high
TEMPO_LIMITE_GROQ_S = 15
TEMPO_LIMITE_TOTAL_IA_S = 55  # o app espera até 60 s (RNF02)
# Corte do texto do currículo enviado à IA: cabe com folga no limite gratuito do Groq
# (8 mil tokens por minuto) e no contexto do modelo do Ollama
MAX_CARACTERES_CURRICULO_IA = 12000
