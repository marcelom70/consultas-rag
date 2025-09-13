# Sistema RAG com PostgreSQL

Sistema de **Retrieval-Augmented Generation (RAG)** com interface web, integrado ao PostgreSQL para armazenamento de documentos e histórico de consultas.

## 🚀 Características

- **Interface Web Moderna**: Interface responsiva e intuitiva
- **Sistema RAG Completo**: Busca e geração de respostas baseadas em documentos
- **PostgreSQL**: Armazenamento robusto de documentos e metadados
- **API RESTful**: Endpoints completos para integração
- **Gerenciamento de Documentos**: Adicionar, visualizar e remover documentos
- **Histórico de Consultas**: Rastreamento completo das interações
- **Docker Support**: Containerização completa da aplicação

## 🛠 Tecnologias Utilizadas

- **Backend**: Flask, LangChain, PostgreSQL
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla), Bootstrap 5
- **IA**: OpenAI API (configurável)
- **Banco de Dados**: PostgreSQL com extensões para busca textual
- **Containerização**: Docker e Docker Compose

## 📦 Instalação

### Opção 1: Docker (Recomendado)

1. Clone o repositório:
```bash
git clone <seu-repositorio>
cd hackathon
```

2. Execute com Docker Compose:
```bash
# Apenas aplicação e banco
docker-compose up -d

# Com pgAdmin para administração
docker-compose --profile admin up -d
```

3. Acesse a aplicação:
- **Aplicação**: http://localhost:5000
- **pgAdmin** (opcional): http://localhost:8080

### Opção 2: Instalação Local

1. **Pré-requisitos**:
   - Python 3.8+
   - PostgreSQL 12+
   - pip

2. **Instalar dependências**:
```bash
pip install -r requirements.txt
```

3. **Configurar banco de dados**:
```bash
# Editar configurações em config.py ou definir variáveis de ambiente
export DB_HOST=localhost
export DB_NAME=rag_database
export DB_USER=postgres
export DB_PASSWORD=sua_senha

# Executar setup do banco
python setup_database.py --with-sample-data
```

4. **Executar aplicação**:
```bash
# Desenvolvimento
python app.py

# Produção
gunicorn --bind 0.0.0.0:5000 --workers 2 app:app
```

## 🔧 Configuração

### Variáveis de Ambiente

Crie um arquivo `.env` baseado no exemplo:

```bash
# Banco de dados
DB_HOST=localhost
DB_PORT=5432
DB_NAME=rag_database
DB_USER=postgres
DB_PASSWORD=password

# API de IA
OPENAI_API_BASE=https://genailab.tcs.in
OPENAI_API_KEY=sua-chave-api
LLM_MODEL=azure_ai/genailab-maas-DeepSeek-V3-0324

# Aplicação
DEBUG=False
PORT=5000
SECRET_KEY=sua-chave-secreta
```

### Configuração do PostgreSQL

O sistema criará automaticamente as seguintes tabelas:

- `documents`: Armazenamento de documentos
- `query_history`: Histórico de consultas
- `embeddings`: Vetores de embeddings (se disponível)

## 📖 Uso da Aplicação

### Interface Web

1. **Chat RAG**: 
   - Digite perguntas no campo de entrada
   - Receba respostas baseadas nos documentos carregados
   - Visualize o histórico de conversas

2. **Gerenciar Documentos**:
   - Adicione novos documentos com título e conteúdo
   - Visualize documentos existentes
   - Remova documentos desnecessários

3. **Histórico**:
   - Visualize consultas anteriores
   - Clique em consultas para repetir

### API Endpoints

- `POST /api/query`: Fazer consulta RAG
- `GET /api/documents`: Listar documentos
- `POST /api/documents`: Adicionar documento
- `DELETE /api/documents/{id}`: Remover documento
- `GET /api/history`: Obter histórico de consultas
- `GET /api/health`: Status do sistema

### Exemplo de Uso da API

```bash
# Fazer consulta RAG
curl -X POST http://localhost:5000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Como funciona o sistema RAG?"}'

# Adicionar documento
curl -X POST http://localhost:5000/api/documents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Meu Documento",
    "content": "Conteúdo do documento...",
    "metadata": {"categoria": "exemplo"}
  }'
```

## 🔍 Arquitetura do Sistema

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   Database      │
│   (HTML/CSS/JS) │◄──►│   (Flask)       │◄──►│   (PostgreSQL)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   RAG System    │
                       │   (LangChain)   │
                       └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   AI Model      │
                       │   (OpenAI API)  │
                       └─────────────────┘
```

## 📁 Estrutura do Projeto

```
hackathon/
├── app.py                 # Aplicação Flask principal
├── rag_system.py         # Sistema RAG com LangChain
├── database.py           # Gerenciador PostgreSQL
├── config.py             # Configurações da aplicação
├── setup_database.py     # Script de setup do banco
├── requirements.txt      # Dependências Python
├── Dockerfile           # Container da aplicação
├── docker-compose.yml   # Orquestração dos serviços
├── templates/
│   └── index.html       # Interface web principal
├── static/
│   ├── css/
│   │   └── style.css    # Estilos customizados
│   └── js/
│       └── app.js       # Lógica JavaScript
└── README.md           # Este arquivo
```

## 🐛 Troubleshooting

### Problemas Comuns

1. **Erro de Conexão com Banco**:
   - Verifique se PostgreSQL está rodando
   - Confirme credenciais em `config.py`
   - Execute `python setup_database.py`

2. **Erro de API de IA**:
   - Verifique chave da API
   - Confirme URL base da API
   - Teste conectividade de rede

3. **Problemas com Docker**:
   - Execute `docker-compose logs` para ver logs
   - Verifique portas disponíveis
   - Reinicie containers: `docker-compose restart`

### Logs e Monitoramento

```bash
# Ver logs da aplicação
docker-compose logs rag_app

# Ver logs do banco
docker-compose logs postgres

# Monitorar em tempo real
docker-compose logs -f
```

## 🤝 Contribuição

1. Faça fork do projeto
2. Crie uma branch para sua feature
3. Commit suas mudanças
4. Push para a branch
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo LICENSE para detalhes.

## 🆘 Suporte

Para dúvidas ou problemas:
- Abra uma issue no repositório
- Consulte os logs da aplicação
- Verifique a documentação da API

---

**Desenvolvido com ❤️ para facilitar consultas inteligentes com RAG**
