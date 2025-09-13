// Sistema RAG - JavaScript Application
class RAGApp {
    constructor() {
        this.apiBase = '/api';
        this.currentChatId = null;
        
        this.initializeEventListeners();
        this.loadInitialData();
        
        // Auto-focus no input de pergunta
        document.getElementById('question-input').focus();
    }
    
    initializeEventListeners() {
        // Envio de pergunta
        document.getElementById('send-btn').addEventListener('click', () => this.sendQuestion());
        document.getElementById('question-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendQuestion();
            }
        });
        
        // Salvar documento
        document.getElementById('save-document-btn').addEventListener('click', () => this.saveDocument());
        
        // Navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                this.navigateToSection(link.getAttribute('href'));
            });
        });
        
        // Auto-refresh do status
        setInterval(() => this.checkSystemStatus(), 30000); // A cada 30 segundos
    }
    
    async loadInitialData() {
        await Promise.all([
            this.checkSystemStatus(),
            this.loadDocuments(),
            this.loadRecentQueries()
        ]);
    }
    
    navigateToSection(sectionId) {
        // Remover classe active de todos os links
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        
        // Adicionar classe active ao link clicado
        document.querySelector(`[href="${sectionId}"]`).classList.add('active');
        
        // Scroll suave para a seção
        document.querySelector(sectionId).scrollIntoView({
            behavior: 'smooth'
        });
    }
    
    async sendQuestion() {
        const input = document.getElementById('question-input');
        const question = input.value.trim();
        
        if (!question) {
            this.showToast('Por favor, digite uma pergunta.', 'warning');
            return;
        }
        
        // Limpar input e mostrar loading
        input.value = '';
        this.showLoading(true);
        
        // Adicionar pergunta ao chat
        this.addMessageToChat(question, 'user');
        
        try {
            const response = await fetch(`${this.apiBase}/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ question })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Adicionar resposta ao chat
                this.addMessageToChat(data.answer, 'bot');
                
                // Recarregar histórico
                this.loadRecentQueries();
                
                this.showToast('Consulta processada com sucesso!', 'success');
            } else {
                throw new Error(data.error || 'Erro desconhecido');
            }
        } catch (error) {
            console.error('Erro na consulta:', error);
            this.addMessageToChat(`Erro: ${error.message}`, 'bot', true);
            this.showToast('Erro ao processar consulta', 'danger');
        } finally {
            this.showLoading(false);
            input.focus();
        }
    }
    
    addMessageToChat(message, sender, isError = false) {
        const chatContainer = document.getElementById('chat-messages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message message-${sender}`;
        
        const bubbleClass = isError ? 'message-bubble bot error' : `message-bubble ${sender}`;
        const timestamp = new Date().toLocaleTimeString('pt-BR', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
        
        messageDiv.innerHTML = `
            <div class="${bubbleClass}" ${isError ? 'style="background-color: #f8d7da; color: #721c24;"' : ''}>
                ${this.formatMessage(message)}
            </div>
            <div class="message-time">${timestamp}</div>
        `;
        
        // Remover mensagem de boas-vindas se existir
        const welcomeMessage = chatContainer.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
        
        chatContainer.appendChild(messageDiv);
        
        // Scroll para o final
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
    
    formatMessage(message) {
        // Formatação básica de markdown
        return message
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');
    }
    
    showLoading(show) {
        const spinner = document.getElementById('loading-spinner');
        const sendBtn = document.getElementById('send-btn');
        
        if (show) {
            spinner.style.display = 'block';
            sendBtn.disabled = true;
            sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Processando...';
        } else {
            spinner.style.display = 'none';
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<i class="fas fa-paper-plane me-1"></i>Enviar';
        }
    }
    
    async checkSystemStatus() {
        try {
            const response = await fetch(`${this.apiBase}/health`);
            const data = await response.json();
            
            const statusDiv = document.getElementById('system-status');
            const isHealthy = response.ok && data.status === 'healthy';
            
            statusDiv.innerHTML = `
                <div class="status-indicator ${isHealthy ? 'status-healthy' : 'status-unhealthy'}">
                    <i class="fas ${isHealthy ? 'fa-check-circle' : 'fa-exclamation-triangle'} status-icon"></i>
                    <div>
                        <div><strong>Sistema:</strong> ${isHealthy ? 'Online' : 'Offline'}</div>
                        <div><strong>Banco:</strong> ${data.database === 'connected' ? 'Conectado' : 'Desconectado'}</div>
                        <small>Atualizado: ${new Date(data.timestamp).toLocaleTimeString('pt-BR')}</small>
                    </div>
                </div>
            `;
        } catch (error) {
            console.error('Erro ao verificar status:', error);
            document.getElementById('system-status').innerHTML = `
                <div class="status-indicator status-unhealthy">
                    <i class="fas fa-times-circle status-icon"></i>
                    <div>Erro ao verificar status</div>
                </div>
            `;
        }
    }
    
    async loadDocuments() {
        try {
            const response = await fetch(`${this.apiBase}/documents`);
            const data = await response.json();
            
            const documentsDiv = document.getElementById('documents-list');
            
            if (data.documents && data.documents.length > 0) {
                documentsDiv.innerHTML = data.documents.map(doc => `
                    <div class="document-card" data-doc-id="${doc.id}">
                        <div class="document-title">${this.escapeHtml(doc.title)}</div>
                        <div class="document-content">${this.escapeHtml(doc.content.substring(0, 100))}${doc.content.length > 100 ? '...' : ''}</div>
                        <div class="document-meta">
                            <small>${new Date(doc.created_at).toLocaleDateString('pt-BR')}</small>
                            <button class="btn btn-sm btn-outline-danger" onclick="ragApp.deleteDocument(${doc.id})">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </div>
                `).join('');
            } else {
                documentsDiv.innerHTML = `
                    <div class="text-center text-muted">
                        <i class="fas fa-folder-open"></i>
                        <p class="mt-2">Nenhum documento encontrado</p>
                    </div>
                `;
            }
        } catch (error) {
            console.error('Erro ao carregar documentos:', error);
            document.getElementById('documents-list').innerHTML = `
                <div class="text-center text-danger">
                    <i class="fas fa-exclamation-triangle"></i>
                    <p class="mt-2">Erro ao carregar documentos</p>
                </div>
            `;
        }
    }
    
    async saveDocument() {
        const title = document.getElementById('document-title').value.trim();
        const content = document.getElementById('document-content').value.trim();
        const metadataText = document.getElementById('document-metadata').value.trim();
        
        if (!title || !content) {
            this.showToast('Título e conteúdo são obrigatórios', 'warning');
            return;
        }
        
        let metadata = {};
        if (metadataText) {
            try {
                metadata = JSON.parse(metadataText);
            } catch (error) {
                this.showToast('Metadados devem ser um JSON válido', 'warning');
                return;
            }
        }
        
        try {
            const response = await fetch(`${this.apiBase}/documents`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ title, content, metadata })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.showToast('Documento salvo com sucesso!', 'success');
                
                // Limpar formulário
                document.getElementById('add-document-form').reset();
                
                // Fechar modal
                const modal = bootstrap.Modal.getInstance(document.getElementById('addDocumentModal'));
                modal.hide();
                
                // Recarregar lista de documentos
                this.loadDocuments();
            } else {
                throw new Error(data.error || 'Erro ao salvar documento');
            }
        } catch (error) {
            console.error('Erro ao salvar documento:', error);
            this.showToast('Erro ao salvar documento', 'danger');
        }
    }
    
    async deleteDocument(docId) {
        if (!confirm('Tem certeza que deseja excluir este documento?')) {
            return;
        }
        
        try {
            const response = await fetch(`${this.apiBase}/documents/${docId}`, {
                method: 'DELETE'
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.showToast('Documento excluído com sucesso!', 'success');
                this.loadDocuments();
            } else {
                throw new Error(data.error || 'Erro ao excluir documento');
            }
        } catch (error) {
            console.error('Erro ao excluir documento:', error);
            this.showToast('Erro ao excluir documento', 'danger');
        }
    }
    
    async loadRecentQueries() {
        try {
            const response = await fetch(`${this.apiBase}/history?limit=10`);
            const data = await response.json();
            
            const historyDiv = document.getElementById('recent-queries');
            
            if (data.history && data.history.length > 0) {
                historyDiv.innerHTML = data.history.map(item => `
                    <div class="history-item" onclick="ragApp.repeatQuery('${this.escapeHtml(item.question)}')">
                        <div class="history-question">${this.escapeHtml(item.question)}</div>
                        <div class="history-answer">${this.escapeHtml(item.answer.substring(0, 100))}${item.answer.length > 100 ? '...' : ''}</div>
                        <div class="history-time">${new Date(item.created_at).toLocaleString('pt-BR')}</div>
                    </div>
                `).join('');
            } else {
                historyDiv.innerHTML = `
                    <div class="text-center text-muted">
                        <i class="fas fa-history"></i>
                        <p class="mt-2">Nenhuma consulta recente</p>
                    </div>
                `;
            }
        } catch (error) {
            console.error('Erro ao carregar histórico:', error);
            document.getElementById('recent-queries').innerHTML = `
                <div class="text-center text-danger">
                    <i class="fas fa-exclamation-triangle"></i>
                    <p class="mt-2">Erro ao carregar histórico</p>
                </div>
            `;
        }
    }
    
    repeatQuery(question) {
        document.getElementById('question-input').value = question;
        document.getElementById('question-input').focus();
    }
    
    showToast(message, type = 'info') {
        const toast = document.getElementById('notification-toast');
        const toastMessage = document.getElementById('toast-message');
        const toastHeader = toast.querySelector('.toast-header i');
        
        // Definir ícone e classe baseado no tipo
        const typeConfig = {
            success: { icon: 'fa-check-circle', class: 'text-success' },
            warning: { icon: 'fa-exclamation-triangle', class: 'text-warning' },
            danger: { icon: 'fa-times-circle', class: 'text-danger' },
            info: { icon: 'fa-info-circle', class: 'text-primary' }
        };
        
        const config = typeConfig[type] || typeConfig.info;
        
        toastHeader.className = `fas ${config.icon} ${config.class} me-2`;
        toastMessage.textContent = message;
        
        // Mostrar toast
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Inicializar aplicação quando DOM estiver carregado
document.addEventListener('DOMContentLoaded', () => {
    window.ragApp = new RAGApp();
});

// Adicionar tratamento de erros globais
window.addEventListener('error', (event) => {
    console.error('Erro global:', event.error);
});

// Service Worker para cache (opcional)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        // Registrar service worker se necessário
    });
}
