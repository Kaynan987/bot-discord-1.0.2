from base.audio_entity import AudioEntity
from yt_dlp import YoutubeDL
import discord

class Player(AudioEntity):
    def __init__(self):
        super().__init__("Player de Música")

        # Configuração padrão do yt-dlp
        self.ydl_opts = {
            'format': 'bestaudio[ext=webm]/bestaudio/best',
            'quiet': True,
            'nocheckcertificate': True,
            'default_search': 'auto',
            'source_address': '0.0.0.0',
            'http_headers': {
                'User-Agent': (
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                    'AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/114.0.0.0 Safari/537.36'
                )
            }
        }

    def play(self, voice_channel, url, after_callback=None, loop_forever=False, volume=0.5):
        try:
            with YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                # Se for playlist, pega a primeira música válida
                if 'entries' in info:
                    info = next((entry for entry in info['entries'] if entry), None)
                    if not info:
                        raise Exception("❌ Playlist inválida ou vazia.")

                # Extrai URL do áudio
                if 'url' in info:
                    audio_url = info['url']
                elif 'formats' in info and len(info['formats']) > 0 :
                    best_audio = next(
                        (f for f in info['formats'] if f.get('acodec') != 'none'),
                        info['formats'][0]
                    )
                    audio_url = best_audio['url']
                else:
                    raise Exception("❌ Não foi possível extrair o link de áudio.")

           
    
           
            # Opções do ffmpeg
           
           
            base_before_opts = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
            if loop_forever:
                before_opts = f"-stream_loop -1 {base_before_opts}"
            else:
                before_opts = base_before_opts

            ffmpeg_options = {
                'before_options': before_opts,
                'options': '-vn -err_detect ignore_err -timeout 5000000'
            }

            # Cria fonte de áudio com volume configurável
            source = discord.FFmpegPCMAudio(audio_url, **ffmpeg_options)
            source = discord.PCMVolumeTransformer(source, volume=volume)

            # Reproduz no canal de voz
            voice_channel.play(
                source,
                after=lambda e: (
                    print(f"[Player] Finalizou com erro: {e}") if e else None,
                    after_callback(e) if after_callback else None
                )
            )

        except Exception as e:
            print(f"[Player] Erro ao tentar tocar: {e}")
            raise e
        else:               
            print(f"[Player] Tocando: {info.get('title', 'Desconhecido')} ({audio_url})")
            return info.get('title', 'Desconhecido')
        finally:
            ydl.close()
            print("[Player] yt-dlp fechado.")
            self.ydl_opts['source_address'] 