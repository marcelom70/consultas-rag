import os
from pathlib import Path

class Config:
    """Configurações base da aplicação"""
    
    # Diretório base do projeto
    BASE_DIR = Path(__file__).parent.absolute()
    
    # Configurações do Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    # Configurações do Banco de Dados
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')
    DB_NAME = os.environ.get('DB_NAME', 'rag_database')
    DB_USER = os.environ.get('DB_USER', 'postgres')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'password')
    
    # Configurações da API de IA
    OPENAI_API_BASE = os.environ.get('OPENAI_API_BASE', 'https://genailab.tcs.in')
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', 'sk-l-hysgxyLxr8fA10-D8hrg')
    LLM_MODEL = os.environ.get('LLM_MODEL', 'azure_ai/genailab-maas-DeepSeek-V3-0324')
    
    # Configurações de Performance
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 16 * 1024 * 1024))  # 16MB
    
    # Configurações de Cache
    CACHE_TYPE = os.environ.get('CACHE_TYPE', 'simple')
    CACHE_DEFAULT_TIMEOUT = int(os.environ.get('CACHE_DEFAULT_TIMEOUT', 300))
    
    # Configurações de Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'app.log')
    
    @staticmethod
    def get_database_url():
        """Retorna URL de conexão com o banco de dados"""
        return f"postgresql://{Config.DB_USER}:{Config.DB_PASSWORD}@{Config.DB_HOST}:{Config.DB_PORT}/{Config.DB_NAME}"

class DevelopmentConfig(Config):
    """Configurações para desenvolvimento"""
    DEBUG = True
    
class ProductionConfig(Config):
    """Configurações para produção"""
    DEBUG = False
    
class TestingConfig(Config):
    """Configurações para testes"""
    TESTING = True
    DB_NAME = 'rag_database_test'

# Mapeamento de configurações
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
