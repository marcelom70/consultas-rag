from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import os
import logging
from datetime import datetime
from rag_system import RAGSystem
from database import DatabaseManager
import json

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Inicializar sistemas
db_manager = DatabaseManager()
rag_system = RAGSystem(db_manager)

@app.route('/')
def index():
    """Página principal da aplicação"""
    return render_template('index.html')

@app.route('/api/query', methods=['POST'])
def query_rag():
    """Endpoint para consultas RAG"""
    try:
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({
                'error': 'Campo "question" é obrigatório'
            }), 400
        
        question = data['question']
        
        # Log da consulta
        logger.info(f"Nova consulta RAG: {question}")
        
        # Executar consulta RAG
        result = rag_system.query(question)
        
        # Salvar consulta no histórico
        db_manager.save_query_history(question, result)
        
        return jsonify({
            'question': question,
            'answer': result,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Erro na consulta RAG: {str(e)}")
        return jsonify({
            'error': f'Erro interno: {str(e)}'
        }), 500

@app.route('/api/documents', methods=['POST'])
def add_document():
    """Endpoint para adicionar documentos ao banco de dados"""
    try:
        data = request.get_json()
        
        if not data or 'content' not in data:
            return jsonify({
                'error': 'Campo "content" é obrigatório'
            }), 400
        
        content = data['content']
        title = data.get('title', 'Documento sem título')
        metadata = data.get('metadata', {})
        
        # Adicionar documento COM embeddings automáticos
        doc_id = rag_system.add_document_with_embedding(title, content, metadata)
        
        # Recriar índice de embeddings
        rag_system.rebuild_index()
        
        return jsonify({
            'message': 'Documento adicionado com sucesso',
            'document_id': doc_id
        })
        
    except Exception as e:
        logger.error(f"Erro ao adicionar documento: {str(e)}")
        return jsonify({
            'error': f'Erro interno: {str(e)}'
        }), 500

@app.route('/api/documents', methods=['GET'])
def list_documents():
    """Endpoint para listar documentos"""
    try:
        documents = db_manager.get_all_documents()
        return jsonify({
            'documents': documents
        })
    except Exception as e:
        logger.error(f"Erro ao listar documentos: {str(e)}")
        return jsonify({
            'error': f'Erro interno: {str(e)}'
        }), 500

@app.route('/api/documents/<int:doc_id>', methods=['DELETE'])
def delete_document(doc_id):
    """Endpoint para deletar documento"""
    try:
        success = db_manager.delete_document(doc_id)
        
        if success:
            # Recriar índice de embeddings
            rag_system.rebuild_index()
            return jsonify({
                'message': 'Documento deletado com sucesso'
            })
        else:
            return jsonify({
                'error': 'Documento não encontrado'
            }), 404
            
    except Exception as e:
        logger.error(f"Erro ao deletar documento: {str(e)}")
        return jsonify({
            'error': f'Erro interno: {str(e)}'
        }), 500

@app.route('/api/history', methods=['GET'])
def get_query_history():
    """Endpoint para obter histórico de consultas"""
    try:
        limit = request.args.get('limit', 50, type=int)
        history = db_manager.get_query_history(limit)
        
        return jsonify({
            'history': history
        })
    except Exception as e:
        logger.error(f"Erro ao obter histórico: {str(e)}")
        return jsonify({
            'error': f'Erro interno: {str(e)}'
        }), 500

@app.route('/api/embeddings', methods=['GET'])
def get_embeddings():
    """Endpoint para visualizar embeddings gerados"""
    try:
        limit = request.args.get('limit', 50, type=int)
        embeddings = db_manager.get_all_embeddings(limit)
        
        # Adicionar informação se tem embedding ou não
        for emb in embeddings:
            emb['has_embedding'] = bool(emb['embedding_vector'] and emb['embedding_vector'].strip())
            # Não retornar o vetor completo (muito grande), apenas indicar se existe
            if emb['has_embedding']:
                emb['embedding_preview'] = emb['embedding_vector'][:100] + "..."
            emb.pop('embedding_vector', None)  # Remover vetor completo da resposta
        
        return jsonify({
            'embeddings': embeddings,
            'total_count': len(embeddings),
            'with_embeddings': sum(1 for e in embeddings if e['has_embedding'])
        })
    except Exception as e:
        logger.error(f"Erro ao obter embeddings: {e}")
        return jsonify({
            'error': f'Erro interno: {str(e)}'
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Endpoint de health check"""
    try:
        # Verificar conexão com banco
        db_status = db_manager.check_connection()
        
        return jsonify({
            'status': 'healthy',
            'database': 'connected' if db_status else 'disconnected',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    # Inicializar banco de dados
    db_manager.init_database()
    
    # Executar aplicação
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('DEBUG', 'False').lower() == 'true'
    )
