import streamlit as st
import os
import sys

# Adicionar raiz do projeto ao PYTHONPATH para resolver imports 'src'
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)

import json
import logging
import torch
import shutil
from src.mixer import PodcastMixer

# Configuração da Página
st.set_page_config(
    page_title="PodcastFactory AI",
    page_icon="🎙️",
    layout="wide"
)

# Custom Logging Handler para mostrar logs na UI
class StreamlitLogHandler(logging.Handler):
    def __init__(self, container):
        super().__init__()
        self.container = container
        self.text = ""

    def emit(self, record):
        msg = self.format(record)
        self.text += msg + "\n"
        self.container.code(self.text, language="text")

# Sidebar - Configurações e Uploads
st.sidebar.title("🎛️ Estúdio")
st.sidebar.markdown("---")

st.sidebar.subheader("📂 Upload de Vozes (.wav)")
uploaded_voices = st.sidebar.file_uploader("Vozes de Referência", type=["wav"], accept_multiple_files=True)
if uploaded_voices:
    for voice_file in uploaded_voices:
        save_path = os.path.join("/root/podcast_factory/assets/voices", voice_file.name)
        with open(save_path, "wb") as f:
            f.write(voice_file.getbuffer())
    st.sidebar.success(f"{len(uploaded_voices)} vozes salvas!")

st.sidebar.subheader("🎵 Upload de Músicas/SFX")
uploaded_music = st.sidebar.file_uploader("Músicas e Efeitos", type=["mp3", "wav"], accept_multiple_files=True)
if uploaded_music:
    for music_file in uploaded_music:
        save_path = os.path.join("/root/podcast_factory/assets/music", music_file.name)
        with open(save_path, "wb") as f:
            f.write(music_file.getbuffer())
    st.sidebar.success(f"{len(uploaded_music)} áudios salvos!")

st.sidebar.markdown("---")
st.sidebar.info(f"GPU Disponível: {'✅ ' + torch.cuda.get_device_name(0) if torch.cuda.is_available() else '❌ (Rodando em CPU)'}")

# Main Area
st.title("🎙️ PodcastFactory AI")
st.markdown("Crie podcasts complexos a partir de roteiros JSON usando **XTTS v2** e **Mixagem Inteligente**.")

# Input do Roteiro
default_json = """{
  "roteiro": [
    {"tipo": "trilha", "arquivo": "jazz.mp3", "volume": 0.3},
    {"tipo": "fala", "personagem": "Rick", "emoção": "serio", "texto": "Bem-vindos ao PodcastFactory. Eu sou o Rick."},
    {"tipo": "sfx", "arquivo": "risada.mp3"},
    {"tipo": "fala", "personagem": "Convidado", "nome": "Ana", "referencia_voz": "ana.wav", "texto": "Oi Rick! É incrível estar aqui."}
  ]
}"""

json_input = st.text_area("📜 Roteiro (JSON)", value=default_json, height=300)

# Console de Logs
st.subheader("📟 Logs do Sistema")
log_container = st.empty()

if st.button("🚀 GERAR EPISÓDIO", type="primary"):
    # Configurar Logger para UI
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    # Limpar handlers anteriores para evitar duplicação em re-runs
    for handler in logger.handlers[:]:
        if isinstance(handler, StreamlitLogHandler):
            logger.removeHandler(handler)
    
    st_handler = StreamlitLogHandler(log_container)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')
    st_handler.setFormatter(formatter)
    logger.addHandler(st_handler)

    try:
        # Validar JSON
        try:
            script_data = json.loads(json_input)
        except json.JSONDecodeError:
            st.error("Erro: O texto fornecido não é um JSON válido.")
            st.stop()
            
        script_data_dict = script_data if isinstance(script_data, dict) else json.loads(script_data)

        # Instanciar Mixer
        mixer = PodcastMixer()
        
        with st.spinner("Processando... O modelo de IA pode demorar para carregar na primeira vez."):
            final_file = mixer.process_script(script_data_dict)
        
        st.success("✨ Episódio gerado com sucesso!")
        
        # Player de Áudio
        st.audio(final_file)
        
        # Botão de Download
        file_name = os.path.basename(final_file)
        with open(final_file, "rb") as f:
            st.download_button(
                label="⬇️ Baixar MP3",
                data=f,
                file_name=file_name,
                mime="audio/mpeg"
            )

    except Exception as e:
        st.error(f"Ocorreu um erro durante a geração: {str(e)}")
        logger.exception("Erro fatal")
