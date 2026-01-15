#!/bin/bash
set -e

# Cores para logs
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== 🛡️  PodcastFactory Installer v1.0 ===${NC}"

# 1. Verificações de Sistema
echo -e "${BLUE}[1/5] Verificando Sistema...${NC}"

if [ "$EUID" -ne 0 ]; then 
  echo -e "${RED}Por favor, execute como root (sudo ./install.sh)${NC}"
  exit 1
fi

# Checar NVIDIA Driver
if command -v nvidia-smi &> /dev/null; then
    echo -e "${GREEN}✓ Driver NVIDIA detectado:${NC}"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
else
    echo -e "${RED}⚠ ATENÇÃO: Driver NVIDIA não encontrado. O sistema rodará em CPU (muito lento).${NC}"
    echo -e "Recomenda-se usar uma imagem com drivers CUDA pré-instalados (ex: Vast.ai templates)."
    read -p "Deseja continuar mesmo assim? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then exit 1; fi
fi

# 2. Dependências do OS
echo -e "${BLUE}[2/5] Atualizando pacotes e instalando dependências do sistema...${NC}"
apt-get update -qq
apt-get install -y ffmpeg python3-venv python3-dev build-essential git -qq

# 3. Configuração do Ambiente Python
echo -e "${BLUE}[3/5] Configurando Ambiente Virtual...${NC}"

# Remove venv antigo se existir para garantir instalação limpa
if [ -d ".venv" ]; then
    echo "Removendo .venv antigo..."
    rm -rf .venv
fi

python3 -m venv .venv
source .venv/bin/activate

echo "Atualizando pip..."
pip install --upgrade pip setuptools wheel -q

# 4. Instalação de Bibliotecas
echo -e "${BLUE}[4/5] Instalando PyTorch e Dependências de IA...${NC}"

# Instalação Otimizada para CUDA 12.1 (padrão mais recente para RTX 40 series)
# Se falhar, tenta 11.8
echo "Instalando PyTorch (CUDA 12.1)..."
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121

echo "Instalando Dependências do Projeto (Isso pode demorar)..."
pip install -r requirements.txt

# 5. Configurações Finais
echo -e "${BLUE}[5/5] Finalizando setup...${NC}"

# Criar pastas necessárias se não existirem (embora gitkeep cuide disso)
mkdir -p assets/voices assets/music output temp

# Setup de permissões para execução
chmod +x run.sh

echo -e "${GREEN}=== ✅ Instalação Concluída com Sucesso! ===${NC}"
echo -e "Para iniciar o podcast factory, execute:"
echo -e "${BLUE}./run.sh${NC}"
