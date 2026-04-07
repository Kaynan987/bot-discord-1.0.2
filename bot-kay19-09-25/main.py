import os
import discord
from discord.ext import commands
from bot_config import TOKEN
from core.command_handler import CommandHandler
from controles.control_handler import ControlHandler
from controles.painel_ban import PainelBan
import asyncio
import sounddevice as sd
import speech_recognition as sr
from discord import opus
from controles.control_handler import WordFilter


# Carrega Opus manualmente
if not discord.opus.is_loaded():
    try:
        from ctypes.util import find_library
        path = find_library("opus")
        if path:
            discord.opus.load_opus(path)
    except Exception as e:
        print(f"❌ Falha ao carregar Opus: {e}")
print(f"Opus está carregado? {discord.opus.is_loaded()}")

# Configuração dos intents
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.members = True  # Necessário para gerenciamento de membros, banimentos, etc.

class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
        # Instancia os handlers dos comandos
        self.command_handler = CommandHandler(self)
        self.control_handler = ControlHandler(self)

    async def on_ready(self):
        print(f"🎶 Bot está pronto! Logado como {self.user}")

        # Adiciona a view persistente do painel de ban
        # Certifique-se que os botões tenham custom_id e timeout=None para persistência
        self.add_view(PainelBan())

        # Sincroniza comandos de barra e comandos normais
        await self.tree.sync()
        print("🔄 Comandos sincronizados com o Discord.")

# Inicializa e roda o bot
bot = MyBot()
bot.run(TOKEN)
bot.add_cog(WordFilter(bot))