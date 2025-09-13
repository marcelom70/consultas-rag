import psycopg2
from psycopg2.extras import RealDictCursor
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Gerenciador de conexões e operações com PostgreSQL"""
    
    def __init__(self):
        self.connection_params = {
            'host': os.environ.get('DB_HOST', 'localhost'),
            'port': os.environ.get('DB_PORT', '5432'),
            'database': os.environ.get('DB_NAME', 'rag_database'),
            'user': os.environ.get('DB_USER', 'postgres'),
            'password': os.environ.get('DB_PASSWORD', 'password')
        }
        
    @contextmanager
    def get_connection(self):
        """Context manager para conexões com o banco"""
        conn = None
        try:
            conn = psycopg2.connect(**self.connection_params)
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Erro na conexão com banco: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def check_connection(self) -> bool:
        """Verifica se a conexão com o banco está funcionando"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    return True
        except Exception as e:
            logger.error(f"Falha na verificação de conexão: {e}")
            return False
    
    def init_database(self):
        """Inicializa as tabelas do banco de dados"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    # Criar extensão para vetores (se disponível)
                    try:
                        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                        conn.commit()
                        logger.info("Extensão 'vector' instalada/verificada")
                    except Exception as e:
                        conn.rollback()
                        logger.warning("Extensão 'vector' não disponível. Continuando sem suporte a embeddings vetoriais.")
                    
                    # Tabela de documentos
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS documents (
                            id SERIAL PRIMARY KEY,
                            title VARCHAR(500) NOT NULL,
                            content TEXT NOT NULL,
                            metadata JSONB DEFAULT '{}',
                            embedding_vector TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    # Tabela de histórico de consultas
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS query_history (
                            id SERIAL PRIMARY KEY,
                            question TEXT NOT NULL,
                            answer TEXT NOT NULL,
                            metadata JSONB DEFAULT '{}',
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    # Tabela de embeddings (para armazenar vetores separadamente)
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS embeddings (
                            id SERIAL PRIMARY KEY,
                            document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
                            chunk_text TEXT NOT NULL,
                            chunk_index INTEGER DEFAULT 0,
                            embedding_vector TEXT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    
                    # Índices para performance
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_documents_created_at ON documents(created_at);
                    """)
                    
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_query_history_created_at ON query_history(created_at);
                    """)
                    
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS idx_embeddings_document_id ON embeddings(document_id);
                    """)
                    
                    conn.commit()
                    logger.info("Banco de dados inicializado com sucesso")
                    
        except Exception as e:
            logger.error(f"Erro ao inicializar banco de dados: {e}")
            raise
    
    def add_document(self, title: str, content: str, metadata: Dict = None) -> int:
        """Adiciona um novo documento ao banco"""
        if metadata is None:
            metadata = {}
            
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO documents (title, content, metadata)
                        VALUES (%s, %s, %s)
                        RETURNING id
                    """, (title, content, json.dumps(metadata)))
                    
                    doc_id = cur.fetchone()[0]
                    conn.commit()
                    
                    logger.info(f"Documento adicionado com ID: {doc_id}")
                    return doc_id
                    
        except Exception as e:
            logger.error(f"Erro ao adicionar documento: {e}")
            raise
    
    def get_document(self, doc_id: int) -> Optional[Dict]:
        """Recupera um documento específico"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT id, title, content, metadata, created_at, updated_at
                        FROM documents WHERE id = %s
                    """, (doc_id,))
                    
                    result = cur.fetchone()
                    return dict(result) if result else None
                    
        except Exception as e:
            logger.error(f"Erro ao recuperar documento {doc_id}: {e}")
            raise
    
    def get_all_documents(self, limit: int = 100) -> List[Dict]:
        """Recupera todos os documentos"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT id, title, content, metadata, created_at, updated_at
                        FROM documents 
                        ORDER BY created_at DESC
                        LIMIT %s
                    """, (limit,))
                    
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Erro ao recuperar documentos: {e}")
            raise
    
    def search_documents(self, query: str, limit: int = 5) -> List[Dict]:
        """Busca documentos por texto (busca simples)"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Busca simples por texto
                    cur.execute("""
                        SELECT id, title, content, metadata, created_at,
                               ts_rank(to_tsvector('portuguese', title || ' ' || content), 
                                      plainto_tsquery('portuguese', %s)) as rank
                        FROM documents 
                        WHERE to_tsvector('portuguese', title || ' ' || content) @@ plainto_tsquery('portuguese', %s)
                        ORDER BY rank DESC
                        LIMIT %s
                    """, (query, query, limit))
                    
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Erro na busca de documentos: {e}")
            # Fallback para busca simples com LIKE
            try:
                with self.get_connection() as conn:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur:
                        cur.execute("""
                            SELECT id, title, content, metadata, created_at
                            FROM documents 
                            WHERE title ILIKE %s OR content ILIKE %s
                            ORDER BY created_at DESC
                            LIMIT %s
                        """, (f'%{query}%', f'%{query}%', limit))
                        
                        results = cur.fetchall()
                        return [dict(row) for row in results]
            except Exception as fallback_error:
                logger.error(f"Erro no fallback de busca: {fallback_error}")
                raise
    
    def search_embeddings_by_similarity(self, query_embedding: str, limit: int = 5) -> List[Dict]:
        """Busca chunks por similaridade de embedding (implementação futura)"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Por enquanto, retorna os chunks mais recentes
                    # Em uma implementação completa, calcularia similaridade de vetores
                    cur.execute("""
                        SELECT e.id, e.document_id, e.chunk_text, e.chunk_index, 
                               d.title, d.metadata, e.created_at
                        FROM embeddings e
                        JOIN documents d ON e.document_id = d.id
                        WHERE e.embedding_vector != ''
                        ORDER BY e.created_at DESC
                        LIMIT %s
                    """, (limit,))
                    
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Erro na busca por embeddings: {e}")
            return []
    
    def get_all_embeddings(self, limit: int = 100) -> List[Dict]:
        """Recupera todos os embeddings para análise"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT e.id, e.document_id, e.chunk_text, e.chunk_index, 
                               e.embedding_vector, d.title, e.created_at
                        FROM embeddings e
                        JOIN documents d ON e.document_id = d.id
                        ORDER BY e.document_id, e.chunk_index
                        LIMIT %s
                    """, (limit,))
                    
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Erro ao recuperar embeddings: {e}")
            return []
    
    def delete_document(self, doc_id: int) -> bool:
        """Remove um documento"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
                    affected_rows = cur.rowcount
                    conn.commit()
                    
                    return affected_rows > 0
                    
        except Exception as e:
            logger.error(f"Erro ao deletar documento {doc_id}: {e}")
            raise
    
    def save_query_history(self, question: str, answer: str, metadata: Dict = None):
        """Salva uma consulta no histórico"""
        if metadata is None:
            metadata = {}
            
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO query_history (question, answer, metadata)
                        VALUES (%s, %s, %s)
                    """, (question, answer, json.dumps(metadata)))
                    
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Erro ao salvar histórico: {e}")
            # Não propagar erro para não quebrar a consulta principal
    
    def get_query_history(self, limit: int = 50) -> List[Dict]:
        """Recupera histórico de consultas"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT id, question, answer, metadata, created_at
                        FROM query_history 
                        ORDER BY created_at DESC
                        LIMIT %s
                    """, (limit,))
                    
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Erro ao recuperar histórico: {e}")
            return []
    
    def save_embedding(self, document_id: int, chunk_text: str, embedding_vector: str, chunk_index: int = 0):
        """Salva embedding de um chunk de documento"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO embeddings (document_id, chunk_text, chunk_index, embedding_vector)
                        VALUES (%s, %s, %s, %s)
                    """, (document_id, chunk_text, chunk_index, embedding_vector))
                    
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Erro ao salvar embedding: {e}")
            raise
    
    def get_embeddings_for_document(self, document_id: int) -> List[Dict]:
        """Recupera embeddings de um documento"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT id, chunk_text, chunk_index, embedding_vector, created_at
                        FROM embeddings 
                        WHERE document_id = %s
                        ORDER BY chunk_index
                    """, (document_id,))
                    
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                    
        except Exception as e:
            logger.error(f"Erro ao recuperar embeddings: {e}")
            return []
