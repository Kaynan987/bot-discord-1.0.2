import discord
from discord.ext import commands
from discord.ui import View, button, Modal, TextInput
import asyncio
from discord.utils import get
from .painel_ban import PainelBan
from .tempo import parse_tempo  # função para converter 10m, 2h etc em segundos
import os
import re

class ControlHandler:    
    def __init__(self, bot):
        self.bot = bot 
        self.register_commands()

    def register_commands(self):
        @self.bot.command(name="painel-controle")
        @commands.has_permissions(administrator=True)
        async def painel_controle(ctx):
            view = PainelControle(self, ctx.author)
            await ctx.send("Painel de controle aberto. Use os botões abaixo:", view=view)
            
class PainelControle(View):
    def __init__(self, control_handler, author):
        super().__init__(timeout=None)
        self.control_handler = control_handler
        self.author = author

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("❌ Você não pode usar este painel.", ephemeral=True)
            return False
        return True
    
    # ------------------- BOTÕES -------------------
    @button(label="🚫 Banir", style=discord.ButtonStyle.danger)
    async def btn_ban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de ban via thread...", ephemeral=True)
        await self.handle_member_flow(interaction, action="ban")

    @button(label="👢 Expulsar", style=discord.ButtonStyle.danger)
    async def btn_kick(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de kick via thread...", ephemeral=True)
        await self.handle_member_flow(interaction, action="kick")

    @button(label="🔇 Mutar", style=discord.ButtonStyle.secondary)
    async def btn_mute(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de mute via thread...", ephemeral=True)
        await self.handle_member_flow(interaction, action="mute")

    @button(label="🔈 Desmutar", style=discord.ButtonStyle.secondary)
    async def btn_unmute(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de desmute via thread...", ephemeral=True)
        await self.handle_member_flow(interaction, action="unmute")

    @button(label="⛔️ Desbanir", style=discord.ButtonStyle.secondary)
    async def btn_desban(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de desban via thread...", ephemeral=True)
        await self.handle_member_flow(interaction, action="desban")

    @button(label="➕ Criar Canal", style=discord.ButtonStyle.success)
    async def btn_create_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de criação de canal via thread...", ephemeral=True)
        await self.handle_channel_flow(interaction, action="create")

    @button(label="❌ Deletar Canal", style=discord.ButtonStyle.danger)
    async def btn_delete_channel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de deletar canal via thread...", ephemeral=True)
        await self.handle_channel_flow(interaction, action="delete")

    @button(label="➕ Adicionar Cargo", style=discord.ButtonStyle.success)
    async def btn_add_role(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de adicionar cargo via thread...", ephemeral=True)
        await self.handle_role_flow(interaction, action="add")

    @button(label="➖ Remover Cargo", style=discord.ButtonStyle.secondary)
    async def btn_remove_role(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrindo fluxo de remover cargo via thread...", ephemeral=True)
        await self.handle_role_flow(interaction, action="remove")
    
    @button(label="🛑 Adicionar Palavra", style=discord.ButtonStyle.danger)
    async def add_word(self, interaction: discord.Interaction, button):
        await interaction.response.send_modal(AddWordModal())

    @button(label="🗑️ Remover Palavra", style=discord.ButtonStyle.secondary)
    async def remove_word(self, interaction: discord.Interaction, button):
        await interaction.response.send_modal(RemoveWordModal())

    @button(label="📜 Listar Palavras", style=discord.ButtonStyle.secondary)
    async def list_words(self, interaction: discord.Interaction, button):
        guild_id = str(interaction.guild.id)
        words = banned_words_memory.get(guild_id, [])
        if not words:
            await interaction.response.send_message("📭 Não há palavras proibidas cadastradas.", ephemeral=True)
        else:
            lista = "\n".join(f"- {w}" for w in words)
            await interaction.response.send_message(f"📜 Palavras proibidas:\n{lista}", ephemeral=True)
    # ------------------- FLUXOS -------------------
    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message("❌ Você não pode usar este painel.", ephemeral=True)
            return False
        return True
    
    
    async def handle_member_flow(self, interaction: discord.Interaction, action: str):
        guild = interaction.guild
        author = interaction.user
        channel = interaction.channel

        thread = await channel.create_thread(
            name=f"{action}-{author.display_name}",
            type=discord.ChannelType.public_thread,
            reason=f"Fluxo de {action}"
        )
        await thread.send(f"{author.mention}, por favor, envie o ID ou mencione o usuário que deseja {action}:")

        def check(m):
            return m.author == author and m.channel == thread

        try:
            msg_member = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
            user_str = msg_member.content.strip()
            member = None
            if user_str.startswith("<@") and user_str.endswith(">"):
                member = guild.get_member(int(user_str.strip("<@!>")))
            else:
                try:
                    member = guild.get_member(int(user_str))
                except:
                    pass

            if not member and action != "desban":
                await thread.send("❌ Usuário não encontrado.")
                await thread.delete()
                return

            # Motivo
            await thread.send("✏️ Qual o motivo? (opcional)")
            msg_motivo = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
            motivo = msg_motivo.content or "Não especificado"

            # Tempo (para mute)
            tempo = 0
            if action == "mute":
                await thread.send("⏱️ Por quanto tempo? (ex: 10m, 2h) ou deixe em branco para permanente")
                msg_tempo = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
                tempo_str = msg_tempo.content.strip()
                tempo = parse_tempo(tempo_str) if tempo_str else 0

            # Executa ação
            if action == "mute":
                mute_role = get(guild.roles, name="Muted")
                if not mute_role:
                    mute_role = await guild.create_role(name="Muted", reason="Criando cargo Muted")
                    for ch in guild.channels:
                        await ch.set_permissions(mute_role, speak=False, send_messages=False, add_reactions=False)
                await member.add_roles(mute_role, reason=motivo)
                await thread.send(f"🔇 {member.mention} foi mutado. Motivo: {motivo}")
                if tempo > 0:
                    await asyncio.sleep(tempo)
                    if mute_role in member.roles:
                        await member.remove_roles(mute_role, reason="Tempo de mute expirado")
                        await thread.send(f"🔈 {member.mention} foi desmutado automaticamente.")
            
            
            

            elif action == "unmute":
                mute_role = get(guild.roles, name="Muted")
                if mute_role in member.roles:
                    await member.remove_roles(mute_role, reason=motivo)
                    await thread.send(f"🔈 {member.mention} foi desmutado.")
                else:
                    await thread.send(f"⚠️ {member.mention} não está mutado.")

            elif action == "kick":
                await member.kick(reason=motivo)
                await thread.send(f"✅ {member.mention} foi expulso.")

            elif action == "ban":
                await member.ban(reason=motivo)
                await thread.send(f"✅ {member.mention} foi banido.")

            elif action == "desban":
                banned_users = [entry async for entry in guild.bans()]
                for ban_entry in banned_users:
                    user = ban_entry.user
                    if str(user.id) == user_str or user.name.lower() == user_str.lower():
                        await guild.unban(user)
                        await thread.send(f"✅ {user.mention} foi desbanido.")

                        # Criar link de convite único
                        invite = await guild.text_channels[0].create_invite(max_uses=1, unique=True)
                        try:
                            await user.send(f"Você foi desbanido do servidor **{guild.name}**! Aqui está o link para entrar de novo: {invite.url}")
                        except:
                            await thread.send(f"⚠️ Não foi possível enviar DM para {user}.")
                        break
                else:
                    await thread.send("❌ Usuário não encontrado na lista de bans.")

            await thread.send("✅ Fluxo concluído. Esta thread será encerrada em 30 segundos.")
            await asyncio.sleep(60)
            await thread.delete()


        except asyncio.TimeoutError:
            await thread.send("⌛ Tempo esgotado. Operação cancelada.")
            await asyncio.sleep(5)
            await thread.delete()


    async def handle_channel_flow(self, interaction: discord.Interaction, action: str):
        guild = interaction.guild
        author = interaction.user
        channel = interaction.channel

        thread = await channel.create_thread(
            name=f"{action}-canal-{author.display_name}",
            type=discord.ChannelType.public_thread,
            reason=f"Fluxo de {action} canal"
        )

        await thread.send("✏️ Qual o nome do canal?")

        def check(m):
            return m.author == author and m.channel == thread

        try:
            msg_name = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
            name = msg_name.content.strip()

            if action == "create":
                await thread.send("Tipo (text/voice)? Deixe em branco para text")
                msg_type = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
                ctype = msg_type.content.strip().lower() or "text"
                if ctype not in ["text", "voice"]:
                    await thread.send("❌ Tipo inválido.")
                    await thread.delete()
                    return
                if ctype == "text":
                    await guild.create_text_channel(name)
                else:
                    await guild.create_voice_channel(name)
                await thread.send(f"✅ Canal '{name}' criado.")

            elif action == "delete":
                ch = get(guild.channels, name=name)
                if not ch:
                    await thread.send(f"❌ Canal '{name}' não encontrado.")
                    await thread.delete()
                    return
                await ch.delete()
                await thread.send(f"✅ Canal '{name}' deletado.")

            await thread.send("✅ Fluxo concluído. Esta thread será encerrada em 30 segundos.")
            await asyncio.sleep(60)
            await thread.delete()

        except asyncio.TimeoutError:
            await thread.send("⌛ Tempo esgotado. Operação cancelada.")
            await asyncio.sleep(5)
            await thread.delete()


    async def handle_role_flow(self, interaction: discord.Interaction, action: str):
        guild = interaction.guild
        author = interaction.user
        channel = interaction.channel

        thread = await channel.create_thread(
            name=f"{action}-cargo-{author.display_name}",
            type=discord.ChannelType.public_thread,
            reason=f"Fluxo de {action} cargo"
        )

        await thread.send("✏️ Qual o ID ou menção do usuário?")

        def check(m):
            return m.author == author and m.channel == thread

        try:
            msg_member = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
            user_str = msg_member.content.strip()
            member = None
            if user_str.startswith("<@") and user_str.endswith(">"):
                member = guild.get_member(int(user_str.strip("<@!>")))
            else:
                try:
                    member = guild.get_member(int(user_str))
                except:
                    pass

            if not member:
                await thread.send("❌ Usuário não encontrado.")
                await thread.delete()
                return

            await thread.send("✏️ Nome do cargo:")
            msg_role = await self.control_handler.bot.wait_for("message", check=check, timeout=60)
            role_name = msg_role.content.strip()
            role = get(guild.roles, name=role_name)
            if not role:
                await thread.send(f"❌ Cargo '{role_name}' não encontrado.")
                await thread.delete()
                return

            if action == "add":
                if role in member.roles:
                    await thread.send(f"⚠️ {member.mention} já possui o cargo.")
                else:
                    await member.add_roles(role)
                    await thread.send(f"✅ Cargo '{role_name}' adicionado a {member.mention}.")
            elif action == "remove":
                if role not in member.roles:
                    await thread.send(f"⚠️ {member.mention} não possui o cargo.")
                else:
                    await member.remove_roles(role)
                    await thread.send(f"✅ Cargo '{role_name}' removido de {member.mention}.")

            await thread.send("✅ Fluxo concluído. Esta thread será encerrada em 30 segundos.")
            await asyncio.sleep(60)
            await thread.delete()

        except asyncio.TimeoutError:
            await thread.send("⌛ Tempo esgotado. Operação cancelada.")
            await asyncio.sleep(5)
            await thread.delete()




# --------------------- MEMÓRIA ---------------------
banned_words_memory = {}
warns = {}

# --------------------- MODAIS ---------------------
class AddWordModal(Modal):
    def __init__(self):
        super().__init__(title="Adicionar Palavra Proibida")
        self.word_input = TextInput(label="Palavra", placeholder="Digite a palavra proibida", required=True, max_length=50)
        self.add_item(self.word_input)

    async def on_submit(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)
        word = self.word_input.value.lower().strip()
        banned_words_memory.setdefault(guild_id, [])
        if word in banned_words_memory[guild_id]:
            await interaction.response.send_message(f"⚠️ A palavra '{word}' já está na lista.", ephemeral=True)
            return
        banned_words_memory[guild_id].append(word)
        await interaction.response.send_message(f"✅ Palavra '{word}' adicionada à lista de proibidas.", ephemeral=True)

class RemoveWordModal(Modal):
    def __init__(self):
        super().__init__(title="Remover Palavra Proibida")
        self.word_input = TextInput(label="Palavra", placeholder="Digite a palavra que deseja remover", required=True, max_length=50)
        self.add_item(self.word_input)

    async def on_submit(self, interaction: discord.Interaction):
        guild_id = str(interaction.guild.id)
        word = self.word_input.value.lower().strip()
        if guild_id not in banned_words_memory or word not in banned_words_memory[guild_id]:
            await interaction.response.send_message(f"⚠️ A palavra '{word}' não está na lista.", ephemeral=True)
            return
        banned_words_memory[guild_id].remove(word)
        await interaction.response.send_message(f"✅ Palavra '{word}' removida da lista de proibidas.", ephemeral=True)

# --------------------- COG FILTRO DE PALAVRAS ---------------------
class WordFilter(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        guild_id = str(message.guild.id)
        user_id = message.author.id
        content = message.content.lower()
        guild_words = banned_words_memory.get(guild_id, [])
        if not any(word in content for word in guild_words):
            return

        warns.setdefault(guild_id, {})
        warns[guild_id].setdefault(user_id, 0)
        warns[guild_id][user_id] += 1
        count = warns[guild_id][user_id]

        if count == 1:
            await message.channel.send(f"⚠️ {message.author.mention}, cuidado! Você usou uma palavra proibida. Este é o seu **1º aviso**.")
        elif count == 2:
            mute_role = get(message.guild.roles, name="Muted")
            if not mute_role:
                mute_role = await message.guild.create_role(name="Muted")
                for ch in message.guild.channels:
                    await ch.set_permissions(mute_role, speak=False, send_messages=False, add_reactions=False)
            await message.author.add_roles(mute_role, reason="2º aviso: palavra proibida")
            await message.channel.send(f"🔇 {message.author.mention} foi mutado por 1 minuto por usar palavras proibidas.")
            await asyncio.sleep(60)
            await message.author.remove_roles(mute_role, reason="Fim do mute automático")
        elif count >= 3:
            try:
                await message.author.ban(reason="3º aviso: uso contínuo de palavras proibidas")
                await message.channel.send(f"🚫 {message.author.mention} foi banido por usar palavras proibidas pela 3ª vez.")
                warns[guild_id][user_id] = 0
            except Exception as e:
                await message.channel.send(f"❌ Não foi possível banir {message.author.mention}: {e}")
        await self.bot.process_commands(message)
