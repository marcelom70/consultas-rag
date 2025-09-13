#!/bin/bash
# Script para instalar locales português no PostgreSQL

set -e

echo "Instalando locales português..."

# Instalar locales necessários
apt-get update
apt-get install -y locales

# Gerar locale português
echo "pt_BR.UTF-8 UTF-8" >> /etc/locale.gen
locale-gen pt_BR.UTF-8

# Verificar se locale foi instalado
locale -a | grep pt_BR || echo "Aviso: Locale pt_BR não disponível, usando C.UTF-8"

echo "Configuração de locale concluída."
