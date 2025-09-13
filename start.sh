#!/bin/bash

# Script de inicialização do Sistema RAG

set -e

echo "🚀 Sistema RAG - Inicialização"
echo "================================"

# Verificar se Docker está disponível
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    echo "🐳 Docker detectado - usando containerização"
    
    # Parar containers existentes
    echo "📦 Parando containers existentes..."
    docker-compose down 2>/dev/null || true
    
    # Construir e iniciar
    echo "🔨 Construindo e iniciando containers..."
    docker-compose up -d --build
    
    echo "⏳ Aguardando serviços iniciarem..."
    sleep 10
    
    # Verificar status
    echo "📊 Status dos serviços:"
    docker-compose ps
    
    echo ""
    echo "✅ Sistema iniciado com sucesso!"
    echo "🌐 Aplicação: http://localhost:5000"
    echo "🗄️  pgAdmin: http://localhost:8080 (usuário: admin@rag.local, senha: admin123)"
    echo ""
    echo "📋 Comandos úteis:"
    echo "  - Ver logs: docker-compose logs -f"
    echo "  - Parar: docker-compose down"
    echo "  - Reiniciar: docker-compose restart"
    
else
    echo "🐍 Docker não encontrado - usando instalação local"
    
    # Verificar Python
    if ! command -v python3 &> /dev/null; then
        echo "❌ Python 3 não encontrado. Por favor, instale Python 3.8+"
        exit 1
    fi
    
    # Verificar PostgreSQL
    if ! command -v psql &> /dev/null; then
        echo "⚠️  PostgreSQL não encontrado. Certifique-se de que está instalado e rodando."
        echo "   Ubuntu/Debian: sudo apt install postgresql postgresql-contrib"
        echo "   CentOS/RHEL: sudo yum install postgresql postgresql-server"
        echo "   macOS: brew install postgresql"
        exit 1
    fi
    
    # Instalar dependências
    if [ ! -d "venv" ]; then
        echo "📦 Criando ambiente virtual..."
        python3 -m venv venv
    fi
    
    echo "📦 Ativando ambiente virtual e instalando dependências..."
    source venv/bin/activate
    pip install -r requirements.txt
    
    # Configurar banco
    echo "🗄️  Configurando banco de dados..."
    python setup_database.py --with-sample-data
    
    # Iniciar aplicação
    echo "🚀 Iniciando aplicação..."
    export FLASK_APP=app.py
    export FLASK_ENV=development
    
    echo ""
    echo "✅ Sistema iniciado com sucesso!"
    echo "🌐 Aplicação: http://localhost:5000"
    echo ""
    echo "📋 Para parar a aplicação, pressione Ctrl+C"
    
    # Executar aplicação
    python app.py
fi
