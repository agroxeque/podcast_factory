#!/bin/bash

# Cores
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${BLUE}=== 🎙️  Iniciando PodcastFactory AI ===${NC}"

# Verificar se venv existe
if [ ! -d "$BASE_DIR/.venv" ]; then
    echo -e "${RED}Erro: Ambiente virtual não encontrado.${NC}"
    echo "Por favor, execute ./install.sh primeiro."
    exit 1
fi

# Ativar Ambiente
source "$BASE_DIR/.venv/bin/activate"

# Verificar GPU
echo -e "Verificando disponibilidade de GPU..."
python3 -c "import torch; print(f'${GREEN}GPU Ativa: {torch.cuda.get_device_name(0)}${NC}' if torch.cuda.is_available() else '${RED}AVISO: Rodando em CPU${NC}')"

# Limpar temp files antigos
echo "Limpando arquivos temporários..."
rm -f "$BASE_DIR/temp/"*.wav 2>/dev/null

# Rodar Aplicação
echo -e "${GREEN}Iniciando Interface Web...${NC}"
export PYTHONPATH="$BASE_DIR"
streamlit run src/app.py --server.port 8501 --server.address 0.0.0.0
