#!/bin/bash

# Script para gerenciar containers do Sistema RAG

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Função para mostrar ajuda
show_help() {
    echo -e "${BLUE}Sistema RAG - Gerenciador de Containers${NC}"
    echo "========================================"
    echo ""
    echo "Uso: $0 [COMANDO]"
    echo ""
    echo "Comandos disponíveis:"
    echo "  start      - Iniciar todos os containers"
    echo "  stop       - Parar todos os containers"
    echo "  restart    - Reiniciar todos os containers"
    echo "  logs       - Mostrar logs em tempo real"
    echo "  status     - Mostrar status dos containers"
    echo "  build      - Reconstruir as imagens"
    echo "  clean      - Parar e remover containers e volumes"
    echo "  admin      - Iniciar com pgAdmin incluído"
    echo "  help       - Mostrar esta ajuda"
    echo ""
    echo "Exemplos:"
    echo "  $0 start          # Iniciar aplicação e banco"
    echo "  $0 admin          # Iniciar com interface de admin do banco"
    echo "  $0 logs           # Ver logs em tempo real"
}

# Verificar se Docker está instalado
check_docker() {
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}❌ Docker não está instalado!${NC}"
        echo "Por favor, instale o Docker primeiro:"
        echo "  Ubuntu/Debian: sudo apt install docker.io docker-compose"
        echo "  CentOS/RHEL: sudo yum install docker docker-compose"
        echo "  macOS: brew install docker docker-compose"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}❌ Docker Compose não está instalado!${NC}"
        exit 1
    fi
}

# Função para iniciar containers
start_containers() {
    echo -e "${BLUE}🚀 Iniciando Sistema RAG com Containers${NC}"
    echo "==========================================="
    
    echo -e "${YELLOW}📦 Construindo imagens...${NC}"
    docker-compose build --no-cache
    
    echo -e "${YELLOW}🔄 Iniciando containers...${NC}"
    docker-compose up -d
    
    echo -e "${YELLOW}⏳ Aguardando serviços iniciarem...${NC}"
    sleep 15
    
    # Verificar status
    if docker-compose ps | grep -q "Up"; then
        echo -e "${GREEN}✅ Containers iniciados com sucesso!${NC}"
        echo ""
        echo -e "${GREEN}🌐 Aplicação disponível em: http://localhost:5000${NC}"
        echo -e "${BLUE}📊 Status dos containers:${NC}"
        docker-compose ps
        echo ""
        echo -e "${YELLOW}💡 Comandos úteis:${NC}"
        echo "  Ver logs:     $0 logs"
        echo "  Parar:        $0 stop"
        echo "  Reiniciar:    $0 restart"
    else
        echo -e "${RED}❌ Erro ao iniciar containers${NC}"
        echo "Verificando logs..."
        docker-compose logs --tail=20
        exit 1
    fi
}

# Função para iniciar com pgAdmin
start_with_admin() {
    echo -e "${BLUE}🚀 Iniciando Sistema RAG com pgAdmin${NC}"
    echo "======================================="
    
    echo -e "${YELLOW}📦 Construindo imagens...${NC}"
    docker-compose build --no-cache
    
    echo -e "${YELLOW}🔄 Iniciando containers com pgAdmin...${NC}"
    docker-compose --profile admin up -d
    
    echo -e "${YELLOW}⏳ Aguardando serviços iniciarem...${NC}"
    sleep 20
    
    if docker-compose ps | grep -q "Up"; then
        echo -e "${GREEN}✅ Containers iniciados com sucesso!${NC}"
        echo ""
        echo -e "${GREEN}🌐 Aplicação: http://localhost:5000${NC}"
        echo -e "${GREEN}🗄️  pgAdmin: http://localhost:8080${NC}"
        echo -e "${YELLOW}   Usuário: admin@rag.local${NC}"
        echo -e "${YELLOW}   Senha: admin123${NC}"
        echo ""
        docker-compose ps
    else
        echo -e "${RED}❌ Erro ao iniciar containers${NC}"
        docker-compose logs --tail=20
        exit 1
    fi
}

# Função para parar containers
stop_containers() {
    echo -e "${YELLOW}🛑 Parando containers...${NC}"
    docker-compose down
    echo -e "${GREEN}✅ Containers parados${NC}"
}

# Função para reiniciar containers
restart_containers() {
    echo -e "${YELLOW}🔄 Reiniciando containers...${NC}"
    docker-compose restart
    echo -e "${GREEN}✅ Containers reiniciados${NC}"
    docker-compose ps
}

# Função para mostrar logs
show_logs() {
    echo -e "${BLUE}📋 Logs do Sistema RAG${NC}"
    echo "======================="
    echo -e "${YELLOW}Pressione Ctrl+C para sair${NC}"
    echo ""
    docker-compose logs -f
}

# Função para mostrar status
show_status() {
    echo -e "${BLUE}📊 Status dos Containers${NC}"
    echo "========================="
    docker-compose ps
    echo ""
    
    # Verificar saúde dos containers
    if docker-compose ps | grep -q "Up.*healthy"; then
        echo -e "${GREEN}✅ Sistema saudável${NC}"
    elif docker-compose ps | grep -q "Up"; then
        echo -e "${YELLOW}⚠️  Containers rodando (verificando saúde...)${NC}"
    else
        echo -e "${RED}❌ Problemas detectados${NC}"
    fi
}

# Função para rebuild
rebuild_containers() {
    echo -e "${YELLOW}🔨 Reconstruindo imagens...${NC}"
    docker-compose down
    docker-compose build --no-cache
    docker-compose up -d
    echo -e "${GREEN}✅ Reconstrução concluída${NC}"
    docker-compose ps
}

# Função para limpeza completa
clean_containers() {
    echo -e "${RED}🧹 Limpeza completa do sistema${NC}"
    echo -e "${YELLOW}⚠️  Isso removerá containers, imagens e volumes!${NC}"
    read -p "Tem certeza? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}Parando containers...${NC}"
        docker-compose down -v --rmi all --remove-orphans
        
        echo -e "${YELLOW}Removendo volumes órfãos...${NC}"
        docker volume prune -f
        
        echo -e "${GREEN}✅ Limpeza concluída${NC}"
    else
        echo -e "${BLUE}Operação cancelada${NC}"
    fi
}

# Verificar Docker
check_docker

# Processar comando
case "${1:-help}" in
    start)
        start_containers
        ;;
    admin)
        start_with_admin
        ;;
    stop)
        stop_containers
        ;;
    restart)
        restart_containers
        ;;
    logs)
        show_logs
        ;;
    status)
        show_status
        ;;
    build)
        rebuild_containers
        ;;
    clean)
        clean_containers
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo -e "${RED}❌ Comando inválido: $1${NC}"
        echo ""
        show_help
        exit 1
        ;;
esac
