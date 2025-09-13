#!/usr/bin/env python3
"""
Script para configurar o banco de dados PostgreSQL para o Sistema RAG
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
import sys
import logging
from config import Config

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_database():
    """Cria o banco de dados se não existir"""
    try:
        # Conectar ao PostgreSQL (banco postgres padrão)
        conn = psycopg2.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database='postgres'  # Conectar ao banco padrão
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        with conn.cursor() as cur:
            # Verificar se o banco já existe
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (Config.DB_NAME,))
            exists = cur.fetchone()
            
            if not exists:
                logger.info(f"Criando banco de dados: {Config.DB_NAME}")
                cur.execute(f'CREATE DATABASE "{Config.DB_NAME}"')
                logger.info("Banco de dados criado com sucesso!")
            else:
                logger.info(f"Banco de dados {Config.DB_NAME} já existe")
        
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Erro ao criar banco de dados: {e}")
        return False

def setup_extensions():
    """Configura extensões do PostgreSQL"""
    try:
        conn = psycopg2.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME
        )
        
        # Tentar instalar extensão vector (para embeddings)
        try:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            conn.commit()
            logger.info("Extensão 'vector' instalada/verificada")
        except Exception as e:
            conn.rollback()
            logger.warning(f"Extensão 'vector' não disponível: {e}")
        
        # Instalar extensão para busca de texto completo (português)
        try:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS unaccent;")
            conn.commit()
            logger.info("Extensão 'unaccent' instalada/verificada")
        except Exception as e:
            conn.rollback()
            logger.warning(f"Extensão 'unaccent' não disponível: {e}")
        
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Erro ao configurar extensões: {e}")
        return False

def create_tables():
    """Cria as tabelas necessárias"""
    try:
        from database import DatabaseManager
        
        db_manager = DatabaseManager()
        db_manager.init_database()
        
        logger.info("Tabelas criadas/verificadas com sucesso!")
        return True
        
    except Exception as e:
        logger.error(f"Erro ao criar tabelas: {e}")
        return False

def insert_sample_data():
    """Insere dados de exemplo (opcional)"""
    try:
        from database import DatabaseManager
        
        db_manager = DatabaseManager()
        
        # Documentos de exemplo
        sample_docs = [
            {
                "title": "Introdução ao Sistema RAG",
                "content": """
                RAG (Retrieval-Augmented Generation) é uma técnica que combina recuperação de informações 
                com geração de texto. O sistema busca documentos relevantes em uma base de conhecimento 
                e usa essas informações para gerar respostas mais precisas e contextualizadas.
                
                Principais componentes:
                1. Base de documentos
                2. Sistema de embeddings
                3. Mecanismo de busca
                4. Modelo de linguagem
                5. Geração de resposta
                """,
                "metadata": {"categoria": "documentacao", "tipo": "introducao"}
            },
            {
                "title": "Como usar o Sistema",
                "content": """
                Para usar este sistema RAG:
                
                1. Adicione documentos através da interface web
                2. Faça perguntas no chat
                3. O sistema buscará informações relevantes nos documentos
                4. Uma resposta será gerada baseada no contexto encontrado
                
                Dicas:
                - Seja específico nas perguntas
                - Use termos-chave relevantes
                - Verifique se há documentos relacionados ao tema
                """,
                "metadata": {"categoria": "tutorial", "tipo": "guia"}
            },
            {
                "title": "Configuração do PostgreSQL",
                "content": """
                Este sistema utiliza PostgreSQL como banco de dados para armazenar:
                
                - Documentos da base de conhecimento
                - Histórico de consultas
                - Embeddings dos textos
                - Metadados dos documentos
                
                Configurações recomendadas:
                - Versão PostgreSQL 12+
                - Extensão vector (opcional, para embeddings)
                - Configuração de memória adequada
                - Índices para performance
                """,
                "metadata": {"categoria": "configuracao", "tipo": "banco_dados"}
            }
        ]
        
        for doc in sample_docs:
            try:
                doc_id = db_manager.add_document(
                    doc["title"], 
                    doc["content"], 
                    doc["metadata"]
                )
                logger.info(f"Documento de exemplo criado: ID {doc_id} - {doc['title']}")
            except Exception as e:
                logger.warning(f"Erro ao criar documento de exemplo '{doc['title']}': {e}")
        
        logger.info("Dados de exemplo inseridos com sucesso!")
        return True
        
    except Exception as e:
        logger.error(f"Erro ao inserir dados de exemplo: {e}")
        return False

def test_connection():
    """Testa a conexão com o banco"""
    try:
        from database import DatabaseManager
        
        db_manager = DatabaseManager()
        if db_manager.check_connection():
            logger.info("✅ Conexão com banco de dados funcionando!")
            return True
        else:
            logger.error("❌ Falha na conexão com banco de dados")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erro ao testar conexão: {e}")
        return False

def main():
    """Função principal de setup"""
    logger.info("🚀 Iniciando configuração do banco de dados...")
    
    # Mostrar configurações
    logger.info(f"Host: {Config.DB_HOST}:{Config.DB_PORT}")
    logger.info(f"Banco: {Config.DB_NAME}")
    logger.info(f"Usuário: {Config.DB_USER}")
    
    steps = [
        ("Criando banco de dados", create_database),
        ("Configurando extensões", setup_extensions),
        ("Criando tabelas", create_tables),
        ("Testando conexão", test_connection)
    ]
    
    for step_name, step_func in steps:
        logger.info(f"📋 {step_name}...")
        if not step_func():
            logger.error(f"❌ Falha em: {step_name}")
            sys.exit(1)
        logger.info(f"✅ {step_name} - Concluído")
    
    # Perguntar se deve inserir dados de exemplo
    if len(sys.argv) > 1 and sys.argv[1] == "--with-sample-data":
        logger.info("📋 Inserindo dados de exemplo...")
        if insert_sample_data():
            logger.info("✅ Dados de exemplo inseridos")
        else:
            logger.warning("⚠️  Falha ao inserir dados de exemplo (não crítico)")
    
    logger.info("🎉 Configuração do banco de dados concluída com sucesso!")
    logger.info("💡 Para inserir dados de exemplo, execute: python setup_database.py --with-sample-data")

if __name__ == "__main__":
    main()
