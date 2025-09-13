from langchain_openai import ChatOpenAI
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OpenAIEmbeddings
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.text_splitter import RecursiveCharacterTextSplitter
import httpx
import os
import logging
from typing import List, Dict, Optional
import json
import tempfile
import shutil
from database import DatabaseManager

logger = logging.getLogger(__name__)

class RAGSystem:
    """Sistema RAG integrado com PostgreSQL"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        
        # Configuração do cliente HTTP
        self.client = httpx.Client(verify=False)
        
        # Configurar LLM (inicialização simplificada)
        try:
            self.llm = ChatOpenAI(
                base_url="https://genailab.tcs.in",
                model="azure_ai/genailab-maas-DeepSeek-V3-0324",
                api_key="sk-l-hysgxyLxr8fA10-D8hrg",
                temperature=0
            )
        except Exception as e:
            logger.warning(f"Erro ao inicializar LLM com http_client: {e}")
            # Fallback sem http_client
            self.llm = ChatOpenAI(
                base_url="https://genailab.tcs.in",
                model="azure_ai/genailab-maas-DeepSeek-V3-0324",
                api_key="sk-l-hysgxyLxr8fA10-D8hrg",
                temperature=0
            )
        
        # Configurar embeddings (usar local por padrão por enquanto)
        logger.info("Inicializando sistema de embeddings...")
        
        # Usar embeddings locais diretamente (mais confiável)
        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            self.embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
            logger.info("✅ Usando HuggingFace Embeddings locais")
        except Exception as e:
            logger.warning(f"HuggingFace Embeddings indisponível: {e}")
            # Fallback final: embeddings simulados
            self.embeddings = None
            logger.warning("⚠️  Usando embeddings simulados (hash)")
        
        # Text splitter para chunks
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        
        # Template do prompt
        self.prompt_template = """Use o contexto abaixo para responder a pergunta de forma precisa e detalhada.
        
Contexto:
{context}

Pergunta: {question}

Instruções:
- Se a informação não estiver no contexto, diga claramente que não tem essa informação
- Cite as fontes quando possível
- Seja preciso e objetivo na resposta

Resposta:"""
        
        self.prompt = PromptTemplate(
            template=self.prompt_template, 
            input_variables=["context", "question"]
        )
        
        # Vectorstore (será criado dinamicamente)
        self.vectorstore = None
        self.vectorstore_path = None
    
    def _create_documents_from_db(self, query: str, limit: int = 5) -> List[Document]:
        """Cria documentos LangChain a partir dos dados do PostgreSQL"""
        try:
            # Buscar documentos relevantes no banco
            db_docs = self.db_manager.search_documents(query, limit)
            
            if not db_docs:
                logger.warning(f"Nenhum documento encontrado para: {query}")
                return []
            
            documents = []
            for doc in db_docs:
                # Dividir documento em chunks se necessário
                chunks = self.text_splitter.split_text(doc['content'])
                
                for i, chunk in enumerate(chunks):
                    documents.append(Document(
                        page_content=chunk,
                        metadata={
                            "source": f"document_{doc['id']}",
                            "title": doc['title'],
                            "chunk_index": i,
                            "document_id": doc['id'],
                            "created_at": str(doc['created_at'])
                        }
                    ))
            
            logger.info(f"Criados {len(documents)} chunks de {len(db_docs)} documentos")
            return documents
            
        except Exception as e:
            logger.error(f"Erro ao criar documentos: {e}")
            return []
    
    def _get_all_documents(self) -> List[Document]:
        """Recupera todos os documentos do banco para reindexação"""
        try:
            db_docs = self.db_manager.get_all_documents(limit=1000)  # Ajustar limite conforme necessário
            
            documents = []
            for doc in db_docs:
                # Dividir documento em chunks
                chunks = self.text_splitter.split_text(doc['content'])
                
                for i, chunk in enumerate(chunks):
                    documents.append(Document(
                        page_content=chunk,
                        metadata={
                            "source": f"document_{doc['id']}",
                            "title": doc['title'],
                            "chunk_index": i,
                            "document_id": doc['id'],
                            "created_at": str(doc['created_at'])
                        }
                    ))
            
            return documents
            
        except Exception as e:
            logger.error(f"Erro ao recuperar todos os documentos: {e}")
            return []
    
    def _create_vectorstore(self, documents: List[Document]) -> Optional[Chroma]:
        """Cria vectorstore temporário com os documentos"""
        if not documents:
            return None
            
        # Verificar se embeddings estão disponíveis
        if self.embeddings is None:
            logger.warning("⚠️  Embeddings não disponíveis - usando busca simples no banco")
            return None
            
        try:
            # Criar diretório temporário para o vectorstore
            if self.vectorstore_path:
                shutil.rmtree(self.vectorstore_path, ignore_errors=True)
            
            self.vectorstore_path = tempfile.mkdtemp(prefix="rag_vectorstore_")
            
            # Criar vectorstore
            vectorstore = Chroma.from_documents(
                documents=documents,
                embedding=self.embeddings,
                persist_directory=self.vectorstore_path
            )
            
            # Persistir
            vectorstore.persist()
            
            logger.info("✅ Vectorstore criado com sucesso")
            return vectorstore
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar vectorstore: {e}")
            return None
    
    def rebuild_index(self):
        """Reconstrói o índice de vetores com todos os documentos"""
        try:
            logger.info("Reconstruindo índice de vetores...")
            
            # Recuperar todos os documentos
            documents = self._get_all_documents()
            
            if not documents:
                logger.warning("Nenhum documento encontrado para indexação")
                self.vectorstore = None
                return
            
            # Criar novo vectorstore
            self.vectorstore = self._create_vectorstore(documents)
            
            if self.vectorstore:
                logger.info(f"Índice reconstruído com {len(documents)} chunks")
            else:
                logger.error("Falha ao reconstruir índice")
                
        except Exception as e:
            logger.error(f"Erro ao reconstruir índice: {e}")
    
    def query(self, question: str, use_existing_index: bool = True) -> str:
        """Executa consulta RAG"""
        try:
            logger.info(f"Processando consulta: {question}")
            
            # Estratégia 1: Usar índice existente se disponível e solicitado
            if use_existing_index and self.vectorstore:
                try:
                    qa_chain = RetrievalQA.from_chain_type(
                        llm=self.llm,
                        chain_type="stuff",
                        retriever=self.vectorstore.as_retriever(search_kwargs={"k": 5}),
                        chain_type_kwargs={"prompt": self.prompt}
                    )
                    
                    result = qa_chain.run(question)
                    logger.info("Consulta processada usando índice existente")
                    return result
                    
                except Exception as e:
                    logger.warning(f"Erro ao usar índice existente: {e}. Tentando busca dinâmica...")
            
            # Estratégia 2: Busca dinâmica no banco
            documents = self._create_documents_from_db(question, limit=10)
            
            if not documents:
                return "Não encontrei informações relevantes na base de dados para responder sua pergunta."
            
            # Criar vectorstore temporário
            temp_vectorstore = self._create_vectorstore(documents)
            
            if not temp_vectorstore:
                return "Erro ao processar os documentos. Tente novamente."
            
            # Executar consulta
            qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=temp_vectorstore.as_retriever(search_kwargs={"k": 3}),
                chain_type_kwargs={"prompt": self.prompt}
            )
            
            result = qa_chain.run(question)
            logger.info("Consulta processada usando busca dinâmica")
            
            # Limpar vectorstore temporário
            if self.vectorstore_path != temp_vectorstore.persist_directory:
                shutil.rmtree(temp_vectorstore.persist_directory, ignore_errors=True)
            
            return result
            
        except Exception as e:
            logger.error(f"Erro na consulta RAG: {e}")
            return f"Erro ao processar sua consulta: {str(e)}"
    
    def add_document_with_embedding(self, title: str, content: str, metadata: Dict = None) -> int:
        """Adiciona documento e atualiza embeddings"""
        try:
            # Adicionar documento ao banco
            doc_id = self.db_manager.add_document(title, content, metadata)
            
            # Dividir em chunks e criar embeddings
            chunks = self.text_splitter.split_text(content)
            
            for i, chunk in enumerate(chunks):
                try:
                    if self.embeddings is not None:
                        # Gerar embedding REAL do chunk
                        embedding_vector = self.embeddings.embed_query(chunk)
                        # Converter para string para salvar no banco
                        embedding_str = str(embedding_vector)
                        
                        self.db_manager.save_embedding(doc_id, chunk, embedding_str, i)
                        logger.info(f"Embedding real gerado para chunk {i+1}/{len(chunks)}")
                    else:
                        # Gerar embedding simulado (hash do texto)
                        import hashlib
                        embedding_hash = hashlib.md5(chunk.encode()).hexdigest()
                        embedding_str = f"[hash:{embedding_hash}]"
                        
                        self.db_manager.save_embedding(doc_id, chunk, embedding_str, i)
                        logger.info(f"Embedding simulado gerado para chunk {i+1}/{len(chunks)}")
                        
                except Exception as e:
                    logger.warning(f"Erro ao gerar/salvar embedding do chunk {i}: {e}")
                    # Salvar pelo menos o texto sem embedding
                    self.db_manager.save_embedding(doc_id, chunk, "", i)
            
            logger.info(f"Documento {doc_id} adicionado com {len(chunks)} chunks")
            return doc_id
            
        except Exception as e:
            logger.error(f"Erro ao adicionar documento com embeddings: {e}")
            raise
    
    def cleanup(self):
        """Limpa recursos temporários"""
        try:
            if hasattr(self, 'vectorstore_path') and self.vectorstore_path and os.path.exists(self.vectorstore_path):
                shutil.rmtree(self.vectorstore_path, ignore_errors=True)
                logger.info("Recursos temporários limpos")
        except Exception as e:
            logger.warning(f"Erro ao limpar recursos: {e}")
    
    def __del__(self):
        """Destrutor para limpeza automática"""
        try:
            self.cleanup()
        except:
            pass  # Ignorar erros no destructor


# Função de compatibilidade com o código original
def rag_query(question: str) -> str:
    """Função de compatibilidade com o código original"""
    try:
        from database import DatabaseManager
        
        db_manager = DatabaseManager()
        rag_system = RAGSystem(db_manager)
        
        return rag_system.query(question)
        
    except Exception as e:
        logger.error(f"Erro na função rag_query: {e}")
        return f"Erro ao processar consulta: {str(e)}"
