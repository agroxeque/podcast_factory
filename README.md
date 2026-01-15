# 🎙️ PodcastFactory AI

Plataforma de criação automática de podcasts utilizando IA Generativa (**Coqui XTTS v2**) para clonagem de voz e orquestração de áudio com auto-ducking.

## 🚀 Funcionalidades
- **Clonagem de Voz (Multi-speaker)**: Gere falas realistas a partir de qualquer amostra de áudio (pt-BR suportado).
- **Roteiros em JSON**: Controle total sobre falas, emoções, músicas e efeitos sonoros.
- **Auto-Ducking**: O volume da música de fundo baixa automaticamente quando há falas.
- **Interface Web**: Upload fácil de assets e preview em tempo real.
- **Otimizado para GPU**: Suporte nativo a NVIDIA CUDA (RTX 40 series ready).

## 🛠️ Instalação (Nova VPS)

Este projeto foi desenhado para rodar em instâncias Linux (Ubuntu 20.04+) com GPU NVIDIA.

### 1. Clonar o Repositório
```bash
git clone https://github.com/SEU_USUARIO/podcast_factory.git
cd podcast_factory
```

### 2. Instalação Automática
Execute o script de instalação (necessário root/sudo):
```bash
chmod +x install.sh
./install.sh
```
*O script verificará drivers, instalará FFmpeg, Python venv e todas as dependências de IA.*

## ▶️ Como Usar

### 1. Iniciar o Servidor
```bash
./run.sh
```
Acesse a interface no navegador: **`http://IP_DA_VPS:8501`**

### 2. Fluxo de Trabalho
1.  **Faça Upload** de suas vozes (`.wav`) e músicas (`.mp3`) pela barra lateral.
2.  **Cole seu Roteiro** no editor. Exemplo:
    ```json
    {
      "roteiro": [
        {"tipo": "trilha", "arquivo": "jazz.mp3", "volume": 0.3},
        {"tipo": "fala", "personagem": "Host", "referencia_voz": "host_sample.wav", "texto": "Olá mundo!"},
        {"tipo": "sfx", "arquivo": "vinheta.mp3"}
      ]
    }
    ```
3.  Clique em **GERAR EPISÓDIO**.

## 📋 Requisitos de Hardware
- **GPU**: NVIDIA com pelo menos 8GB VRAM (Recomendado: RTX 3060/4070 ou superior).
- **RAM**: 16GB+.
- **Disco**: 20GB espaço livre.

## 🤝 Contribuição
Sinta-se livre para abrir issues ou PRs.
