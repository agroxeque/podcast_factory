import os
import time
import torch
import re
import logging
from TTS.api import TTS
from pydub import AudioSegment

# Configuração de Logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Garantir termos do Coqui
os.environ["COQUI_TOS_AGREED"] = "1"

# CORREÇÃO PARA PYTORCH 2.6+ (Erro weights_only=True)
try:
    from TTS.tts.configs.xtts_config import XttsConfig
    from TTS.tts.models.xtts import XttsArgs, XttsAudioConfig
    from TTS.config.shared_configs import BaseDatasetConfig
    
    torch.serialization.add_safe_globals([XttsConfig, XttsArgs, XttsAudioConfig, BaseDatasetConfig])
    logger.info("Classes do XTTS adicionadas aos safe globals do PyTorch.")
except Exception as e:
    logger.warning(f"Não foi possível adicionar safe globals: {e}")

class AudioEngine:
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AudioEngine, cls).__new__(cls)
        return cls._instance

    def initialize_model(self):
        """Carrega o modelo XTTS v2 na memória (Singleton)."""
        if self._model is None:
            logger.info("Carregando modelo XTTS v2... Isso pode demorar.")
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Usando dispositivo: {device}")
            
            self._model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
            logger.info("Modelo carregado com sucesso!")
        return self._model

    def generate_voice(self, text, speaker_wav_path, language="pt", emotion_style=None):
        """
        Gera áudio a partir de texto. Separa em chunks SEGUROS (max ~200 chars).
        Retorna: caminho_arquivo, duracao_ms
        """
        model = self.initialize_model()
        
        output_dir = "/root/podcast_factory/temp"
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = int(time.time() * 1000)
        final_output_path = f"{output_dir}/speech_{timestamp}.wav"
        
        # Limite agressivo para evitar erro de 400 tokens (assumindo pior caso de 1 char = 1 token para segurança)
        MAX_CHARS = 200
        
        def split_text_smart(text, max_len):
            # Tenta dividir por pontuação
            sentences = re.split(r'(?<=[.?!;])\s+', text)
            chunks = []
            
            for sentence in sentences:
                while len(sentence) > max_len:
                    # Se uma sentença única for gigante, quebra por vírgula
                    sub_parts = re.split(r'(?<=[,])\s+', sentence)
                    if len(sub_parts) == 1:
                        # Se não tem vírgula, corta hard no espaço
                        space_idx = sentence.rfind(' ', 0, max_len)
                        if space_idx == -1: space_idx = max_len # Corta na marra
                        chunks.append(sentence[:space_idx])
                        sentence = sentence[space_idx:].strip()
                    else:
                        # Reconstrói pedaços menores
                        temp_sent = ""
                        for part in sub_parts:
                            if len(temp_sent) + len(part) < max_len:
                                temp_sent += part + " "
                            else:
                                if temp_sent: chunks.append(temp_sent.strip())
                                temp_sent = part + " "
                        if temp_sent: sentence = temp_sent.strip() # Sobra
                
                if sentence:
                    chunks.append(sentence)
            
            # Segunda passada para agrupar chunks muito pequenos se possível
            final_chunks = []
            current_chunk = ""
            for c in chunks:
                if len(current_chunk) + len(c) < max_len:
                    current_chunk += c + " "
                else:
                    if current_chunk: final_chunks.append(current_chunk.strip())
                    current_chunk = c + " "
            if current_chunk: final_chunks.append(current_chunk.strip())
            
            return final_chunks

        # SEMPRE usa a lógica de chunking para segurança
        chunks = split_text_smart(text, MAX_CHARS)
        logger.info(f"Texto total: {len(text)} chars. Dividido em {len(chunks)} chunks.")

        if len(chunks) == 0:
            # Caso texto vazio ou inválido
            return None, 0

        combined = AudioSegment.empty()
        
        for i, chunk in enumerate(chunks):
            if not chunk.strip(): continue
            
            # Garante que chunk não passe do limite mesmo após split (falha de alg)
            if len(chunk) > 400: # Limite extremo do XTTS token-wise, mas em chars
                 chunk = chunk[:400]
            
            chunk_path = f"{output_dir}/chunk_{timestamp}_{i}.wav"
            logger.info(f"Gerando chunk {i+1}/{len(chunks)} ({len(chunk)} chars): '{chunk[:20]}...'")
            
            try:
                model.tts_to_file(
                    text=chunk,
                    file_path=chunk_path,
                    speaker_wav=speaker_wav_path,
                    language=language
                )
                seg = AudioSegment.from_wav(chunk_path)
                combined += seg
                if os.path.exists(chunk_path): os.remove(chunk_path)
            except Exception as e:
                logger.error(f"Erro ao gerar chunk '{chunk}': {e}")
                # Continua para tentar salvar o que conseguiu, ou raise? 
                # Melhor falhar se for script sério, mas aqui tentamos recuperar.
        
        # Se nada foi gerado, erro
        if len(combined) == 0:
             raise Exception("Nenhum áudio foi gerado (possível erro em todos os chunks).")

        combined.export(final_output_path, format="wav")

        # Retornar duração e path
        # Usar try/except caso arquivo não tenha sido criado por erro total
        try:
            final_audio = AudioSegment.from_wav(final_output_path)
            duration_ms = len(final_audio)
            return final_output_path, duration_ms
        except Exception as e:
             logger.error("Falha ao ler arquivo final gerado.")
             raise e

engine = AudioEngine()

def get_engine():
    return engine
