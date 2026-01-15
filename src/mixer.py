import os
import logging
from pydub import AudioSegment
from src.audio_engine import get_engine

logger = logging.getLogger(__name__)

class PodcastMixer:
    def __init__(self):
        self.engine = get_engine()
        self.base_path = "/root/podcast_factory"
        self.music_path = os.path.join(self.base_path, "assets", "music")
        self.voices_path = os.path.join(self.base_path, "assets", "voices")
        self.output_path = os.path.join(self.base_path, "output")
    
    def process_script(self, script_json):
        """
        Processa o roteiro e gera o podcast final.
        script_json: Dict contendo a chave "roteiro" com a lista de ações.
        """
        roteiro = script_json.get("roteiro", [])
        
        # Track Principal (Voz + SFX sequenciais)
        voice_track = AudioSegment.silent(duration=0)
        
        # Metadados para montagem final
        # Lista de (start_ms, end_ms) onde há fala (para ducking)
        speech_intervals = []
        
        # Lista de eventos de música: (file_name, start_ms_in_timeline, volume)
        music_events = []
        
        # Estado atual
        current_music_file = None
        current_music_volume = 1.0
        
        logger.info("Iniciando processamento do roteiro...")
        
        for item in roteiro:
            tipo = item.get("tipo")
            
            if tipo == "fala":
                # Extrair dados
                text = item.get("texto")
                personagem = item.get("personagem")
                ref_voice = item.get("referencia_voz")
                
                # Se não tiver ref_voice, tentar achar pelo nome ou usar default (ou erro)
                if not ref_voice:
                    # Tenta achar arquivo com nome do personagem
                    possible_path = f"{personagem.lower()}.wav"
                    if os.path.exists(os.path.join(self.voices_path, possible_path)):
                        ref_voice = possible_path
                    else:
                        # Fallback ou Erro? Prompt pede tratamento de erro.
                        raise FileNotFoundError(f"Voz de referência não encontrada para {personagem}. Especifique 'referencia_voz' ou crie {possible_path} em assets/voices.")
                
                full_voice_path = os.path.join(self.voices_path, ref_voice)
                if not os.path.exists(full_voice_path):
                     raise FileNotFoundError(f"Arquivo de voz não encontrado: {full_voice_path}")
                
                # Gerar áudio
                logger.info(f"Gerando fala para {personagem}...")
                wav_path, duration_ms = self.engine.generate_voice(
                    text=text, 
                    speaker_wav_path=full_voice_path,
                    language=item.get("language", "pt")
                )
                
                # Carregar áudio gerado
                segment = AudioSegment.from_wav(wav_path)
                
                # Registrar intervalo para ducking
                start_ms = len(voice_track)
                end_ms = start_ms + len(segment)
                speech_intervals.append((start_ms, end_ms))
                
                # Adicionar à trilha de voz
                voice_track += segment
                
            elif tipo == "sfx":
                filename = item.get("arquivo")
                full_path = os.path.join(self.music_path, filename) # SFX em music? assets/music diz prompt
                
                if not os.path.exists(full_path):
                    logger.warning(f"SFX não encontrado: {full_path}. Pulando.")
                    continue
                    
                sfx_segment = AudioSegment.from_file(full_path)
                logger.info(f"Adicionando SFX: {filename}")
                voice_track += sfx_segment
                
            elif tipo == "trilha":
                # Define mudança de trilha no ponto atual
                filename = item.get("arquivo")
                volume = item.get("volume", 1.0) # 0.0 to 1.0 or dB? Assumindo float 0-1 multiplier ou ajuste dB pydub (-something)
                # Pydub manipula volume em dB. Se input for 0.3, vamos assumir que é linear amplitude e converter ou tratar como ajuste.
                # O prompt diz "volume": 0.3. Normalmente isso é amplitude relativa.
                
                current_timestamp = len(voice_track)
                music_events.append({
                    "file": filename,
                    "start": current_timestamp,
                    "volume": volume
                })
        
        # Construção da Trilha Sonora (Background)
        logger.info("Montando trilha sonora e aplicando Auto-Ducking...")
        
        total_duration = len(voice_track)
        # Se houver música tocando além da voz, podemos estender? 
        # Vamos limitar ao tamanho da voz/sfx (padrão podcast editor) ou dar uma margem.
        # Vamos criar um canvas de background.
        
        background = AudioSegment.silent(duration=total_duration + 1000) # +1seg margem
        
        # Renderizar Música
        # Estratégia: Criar segmentos de música preenchendo os espaços.
        # Se tivermos eventos em ms: 0: Jazz, 30000: Rock. 
        # Jazz toca de 0 a 30000. Rock toca de 30000 até o fim.
        
        if not music_events:
            logger.info("Nenhuma trilha definida.")
            final_mix = voice_track
        else:
            # Processar eventos de música
            temp_bg = AudioSegment.silent(duration=total_duration + 5000)
            
            for i, event in enumerate(music_events):
                start = event["start"]
                # Onde termina essa música? No próximo evento ou no fim.
                if i < len(music_events) - 1:
                    end = music_events[i+1]["start"]
                else:
                    end = total_duration + 2000 # Vai até o fim
                
                duration_needed = end - start
                if duration_needed <= 0: continue
                
                # Carregar música
                music_file = os.path.join(self.music_path, event["file"])
                if not os.path.exists(music_file):
                    logger.warning(f"Música não encontrada: {music_file}")
                    continue
                
                music_seg = AudioSegment.from_file(music_file)
                
                # Ajustar volume base
                # Pydub volume is in dB. conversion: ratio_to_db import?
                # Simples: audio - 10 refere-se a dB. 
                # Se volume for 0.3 (30%), isso é aprox -10dB.
                # Fórmula: 20 * log10(vol).
                import math
                if event["volume"] > 0:
                    gain_db = 20 * math.log10(event["volume"])
                else:
                    gain_db = -100 # mute
                
                music_seg = music_seg + gain_db
                
                # Loop se necessário para cobrir duration_needed
                while len(music_seg) < duration_needed:
                    music_seg += music_seg
                
                # Cortar tamanho exato
                music_chunk = music_seg[:duration_needed]
                
                # Colar no background temporário
                # Nota: overlay não funciona bem se "colar por cima" limpo. 
                # Melhor criar uma track silenciosa e colar nela, ou usar append se for sequencial sem crossfade.
                # Aqui estamos preenchendo blocos de tempo. Background inicial é Silent.
                # overlay suporta position.
                temp_bg = temp_bg.overlay(music_chunk, position=start)
            
            # Cortar background para tamanho final
            background = temp_bg[:total_duration]
            
            # Aplicar Auto-Ducking
            # O prompt pede: quando houver "fala", volume -15dB.
            # Vamos iterar os speech_intervals e reduzir volume nessas partes.
            # Isso é complexo no Pydub pq não tem automação de envelope fácil.
            # Workaround: Fatiar o background em pedaços (fala vs não-fala) e aplicar ganho.
            
            ducked_bg = AudioSegment.empty()
            
            # Precisamos "mapear" o tempo.
            # Ordenar intervalos e preencher os buracos.
            # Intervalos de Fala: [(s1, e1), (s2, e2)...]
            # Vamos criar uma lista de segmentos de tempo: (start, end, is_speech)
            
            segments_map = []
            cursor = 0
            for (s, e) in speech_intervals:
                if s > cursor:
                    # Intervalo de silêncio (música normal)
                    segments_map.append({"start": cursor, "end": s, "duck": False})
                # Intervalo de fala (música baixa)
                segments_map.append({"start": s, "end": e, "duck": True})
                cursor = e
            
            if cursor < len(background):
                segments_map.append({"start": cursor, "end": len(background), "duck": False})
            
            # Construir o background com ducking
            for seg in segments_map:
                chunk = background[seg["start"]:seg["end"]]
                if seg["duck"]:
                    chunk = chunk - 15 # Reduz 15dB
                ducked_bg += chunk
            
            # Mixar
            final_mix = ducked_bg.overlay(voice_track)

        # Salvar
        output_filename = f"podcast_final_{int(os.times()[4])}.mp3"
        full_output_path = os.path.join(self.output_path, output_filename)
        
        logger.info(f"Exportando para {full_output_path}...")
        final_mix.export(full_output_path, format="mp3")
        
        return full_output_path

