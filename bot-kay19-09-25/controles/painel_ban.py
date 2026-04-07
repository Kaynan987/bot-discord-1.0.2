import discord
from .tempo import parse_tempo
import asyncio

# Modal que aparece ao selecionar um membro
class BanModal(discord.ui.Modal, title="Banir Usuário Temporariamente"):
    def __init__(self, member: discord.Member):
        super().__init__()
        self.member = member

        self.add_item(discord.ui.TextInput(label="Tempo (ex: 10m, 2h)", placeholder="Tempo do ban", required=True))
        self.add_item(discord.ui.TextInput(label="Motivo", placeholder="Motivo do ban", required=True))

    async def on_submit(self, interaction: discord.Interaction):
        tempo = self.children[0].value
        motivo = self.children[1].value
        segundos = parse_tempo(tempo)
        if segundos <= 0:
            await interaction.response.send_message("❌ Tempo inválido. Use formatos como `10m`, `2h`.", ephemeral=True)
            return

        try:
            await self.member.send(
                f"🚫 Você foi banido por {tempo} do servidor {interaction.guild.name}.\nMotivo: {motivo}"
            )
        except:
            pass

        try:
            await interaction.guild.ban(self.member, reason=motivo)
            await interaction.response.send_message(
                f"✅ {self.member.mention} foi banido por {tempo}. Motivo: {motivo}", ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(f"❌ Erro ao banir: {e}", ephemeral=True)
            return

        # Espera o tempo do ban para desbanir
        await asyncio.sleep(segundos)
        try:
            await interaction.guild.unban(discord.Object(id=self.member.id), reason="Ban expirado")
        except:
            pass


# Select de membros para ban
class SelectUsuario(discord.ui.Select):
    def __init__(self, membros):
        options = [
            discord.SelectOption(label=m.display_name, value=str(m.id))
            for m in membros if not m.bot
        ]
        super().__init__(placeholder="Escolha um membro para banir", options=options, custom_id="painelban_selectusuario")

    async def callback(self, interaction: discord.Interaction):
        membro_id = int(self.values[0])
        membro = interaction.guild.get_member(membro_id)
        if not membro:
            await interaction.response.send_message("❌ Membro não encontrado.", ephemeral=True)
            return
        await interaction.response.send_modal(BanModal(member=membro))


# Painel de banimento com botão
class PainelBan(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="🚫 Banir Membro", style=discord.ButtonStyle.danger, custom_id="painelban_banir")
    async def banir(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.ban_members:
            await interaction.response.send_message("❌ Você não tem permissão para banir membros.", ephemeral=True)
            return

        membros = [m for m in interaction.guild.members if not m.bot]
        if not membros:
            await interaction.response.send_message("Nenhum membro disponível.", ephemeral=True)
            return

        view = discord.ui.View()
        view.add_item(SelectUsuario(membros))
        await interaction.response.send_message("Selecione o membro a ser banido:", view=view, ephemeral=True)
