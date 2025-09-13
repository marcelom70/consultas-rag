from langchain_openai import ChatOpenAI
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OpenAIEmbeddings
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
import httpx
import os

# Configuração do cliente HTTP
client = httpx.Client(verify=False)

# 1. Configurar o LLM (igual ao seu código)
llm = ChatOpenAI(
    base_url="https://genailab.tcs.in",
    model="azure_ai/genailab-maas-DeepSeek-V3-0324",
    api_key="sk-l-hysgxyLxr8fA10-D8hrg",
    http_client=client,
    temperature=0
)

# 2. Função para acessar o banco de dados (exemplo)
def query_database(query: str, limit: int = 5):
    """
    Função que simula acesso ao banco de dados
    No seu caso real, aqui você conectaria com SQL, MongoDB, etc.
    """
    # Exemplo simulado - substitua pela sua lógica real
    results = [
        {"id": 1, "text": "Informação relevante do banco sobre o tópico", "score": 0.95},
        {"id": 2, "text": "Outro dado importante para contextualizar", "score": 0.88}
    ]
    return results[:limit]

# 3. Criar documentos a partir dos resultados do banco
def create_context_from_db(query: str):
    """Busca informações no BD e transforma em contexto para o LLM"""
    results = query_database(query)
    
    documents = []
    for result in results:
        documents.append(Document(
            page_content=result["text"],
            metadata={"source": "database", "score": result["score"]}
        ))
    
    return documents

# 4. Sistema de Retrieval (busca e recuperação)
def setup_rag_system():
    """Configura o sistema RAG completo"""
    
    # Embeddings (ajuste conforme disponível no seu endpoint)
    embeddings = OpenAIEmbeddings(
        openai_api_base="https://genailab.tcs.in",
        openai_api_key="sk-l-hysgxyLxr8fA10-D8hrg"
    )
    
    # Template do prompt para RAG
    prompt_template = """Use o contexto abaixo para responder a pergunta.
    
    Contexto:
    {context}
    
    Pergunta: {question}
    
    Resposta:"""
    
    PROMPT = PromptTemplate(
        template=prompt_template, input_variables=["context", "question"]
    )
    
    return embeddings, PROMPT

# 5. Função principal RAG
def rag_query(question: str):
    """Executa consulta RAG completa"""
    
    # Buscar contexto do banco de dados
    context_docs = create_context_from_db(question)
    
    if not context_docs:
        return "Não encontrei informações relevantes no banco de dados."
    
    # Configurar sistema RAG
    embeddings, prompt = setup_rag_system()
    
    # Criar vectorstore temporário com o contexto
    vectorstore = Chroma.from_documents(
        documents=context_docs,
        embedding=embeddings
    )
    
    # Configurar chain de QA
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vectorstore.as_retriever(),
        chain_type_kwargs={"prompt": prompt}
    )
    
    # Executar consulta
    result = qa_chain.run(question)
    return result

# Exemplo de uso
if __name__ == "__main__":
    pergunta = "Quais são os principais produtos da empresa?"
    resposta = rag_query(pergunta)
    print(f"Pergunta: {pergunta}")
    print(f"Resposta: {resposta}")