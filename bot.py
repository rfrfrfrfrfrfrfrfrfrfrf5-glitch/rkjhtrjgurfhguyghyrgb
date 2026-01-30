import discord
from discord.ext import commands
from discord import app_commands
import json
import os
import re

# Список брейнрот слов для фильтрации
BRAINROT_WORDS = [
    "skibidi", "скибиди", "sigma", "сигма", "ohio", "огайо", "охайо",
    "rizz", "ризз", "gyatt", "гьят", "fanum", "фанум", "grimace",
    "гримейс", "kai cenat", "кай сенат", "baby gronk", "бэби гронк",
    "livvy dunne", "ливви данн", "edge", "эдж", "edging", "эджинг",
    "mewing", "мьюинг", "looksmax", "лукмакс", "mogger",
    "моггер", "gooning", "гунинг", "aura", "аура", "negative aura",
    "positive aura", "позитивная аура", "негативная аура", "sussy",
    "сасси", "sussy baka", "amogus", "амогус", "slay", "слей",
    "no cap", "ноу кэп", "bussin", "бассин", "fr fr", "фр фр",
    "ong", "on god", "он год", "delulu", "делулу", "simp", "симп",
    "based", "бейзд", "ratio", "рейшио", "npc", "нпс",
    "main character", "мейн кэрактер", "ick", "ик", "sus", "сас",
    "bruh", "бра", "pookie", "пуки", "alpha", "альфа", "beta",
    "бета", "grindset", "гриндсет", "freaky", "фрики", "hawk tuah",
    "хок туа", "bombardiro", "бомбардиро", "crocodilo", "крокодило",
    "tung tung", "тунг тунг", "sahur", "сахур", "tralalero", "тралалеро"
]

CONFIG_FILE = "bot_config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf8") as f:
            return json.load(f)
    return {}

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

hidden_messages = {}

def contains_brainrot(text):
    text_lower = text.lower()
    for word in BRAINROT_WORDS:
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        if pattern.search(text_lower):
            return True, word
    return False, None

def get_viewer_role_id(guild_id):
    config = load_config()
    guild_str = str(guild_id)
    if guild_str in config:
        return config[guild_str].get("viewer_role_id")
    return None

def set_viewer_role_id(guild_id, role_id):
    config = load_config()
    guild_str = str(guild_id)
    if guild_str not in config:
        config[guild_str] = {}
    config[guild_str]["viewer_role_id"] = role_id
    save_config(config)

@bot.event
async def on_ready():
    print(f"Бот {bot.user.name} запущен!")
    try:
        synced = await bot.tree.sync()
        print(f"Синхронизировано {len(synced)} команд")
    except Exception as e:
        print(f"Ошибка синхронизации: {e}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    has_brainrot, found_word = contains_brainrot(message.content)
    
    if has_brainrot:
        viewer_role_id = get_viewer_role_id(message.guild.id)
        
        msg_id = str(message.id)
        hidden_messages[msg_id] = {
            "author": message.author.display_name,
            "author_id": message.author.id,
            "content": message.content,
            "channel_id": message.channel.id,
            "found_word": found_word
        }
        
        await message.delete()
        
        embed = discord.Embed(
            title="🚫 Сообщение скрыто",
            description="Это сообщение содержит брейнрот контент",
            color=discord.Color.red()
        )
        embed.add_field(name="Автор", value=message.author.mention, inline=True)
        embed.add_field(name="Причина", value=f"Обнаружено слово: ||{found_word}||", inline=True)
        
        if viewer_role_id:
            role = message.guild.get_role(viewer_role_id)
            if role:
                embed.add_field(
                    name=f"📝 Содержимое (видно для {role.name})",
                    value=f"||{message.content}||",
                    inline=False
                )
        
        embed.set_footer(text=f"ID сообщения: {msg_id}")
        
        await message.channel.send(embed=embed)
        
        try:
            dm_embed = discord.Embed(
                title="⚠️ Ваше сообщение было скрыто",
                description=f"Ваше сообщение в канале {message.channel.mention} было скрыто из за брейнрот контента.",
                color=discord.Color.orange()
            )
            dm_embed.add_field(name="Обнаруженное слово", value=f"||{found_word}||", inline=False)
            dm_embed.add_field(name="Ваше сообщение", value=f"||{message.content[:500]}||", inline=False)
            await message.author.send(embed=dm_embed)
        except discord.Forbidden:
            pass
    
    await bot.process_commands(message)

@bot.tree.command(name="role", description="Установить роль которая может видеть скрытые сообщения")
@app_commands.describe(role="Роль для просмотра скрытых сообщений")
async def set_role(interaction: discord.Interaction, role: discord.Role):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ Только администраторы могут использовать эту команду!",
            ephemeral=True
        )
        return
    
    set_viewer_role_id(interaction.guild.id, role.id)
    
    embed = discord.Embed(
        title="✅ Роль установлена",
        description=f"Теперь роль {role.mention} может видеть скрытые сообщения с брейнрот контентом.",
        color=discord.Color.green()
    )
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="brainrot_list", description="Показать список фильтруемых слов")
async def brainrot_list(interaction: discord.Interaction):
    words_per_page = 30
    words_text = ", ".join(BRAINROT_WORDS[:words_per_page])
    
    embed = discord.Embed(
        title="📋 Список брейнрот слов",
        description=f"```{words_text}```",
        color=discord.Color.blue()
    )
    
    total_words = len(BRAINROT_WORDS)
    if total_words > words_per_page:
        remaining = total_words - words_per_page
        embed.set_footer(text=f"И ещё {remaining} слов...")
    
    embed.add_field(
        name="Всего слов",
        value=str(total_words),
        inline=True
    )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="add_word", description="Добавить слово в фильтр брейнрота")
@app_commands.describe(word="Слово для добавления в фильтр")
async def add_word(interaction: discord.Interaction, word: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ Только администраторы могут использовать эту команду!",
            ephemeral=True
        )
        return
    
    word_lower = word.lower()
    if word_lower not in BRAINROT_WORDS:
        BRAINROT_WORDS.append(word_lower)
        await interaction.response.send_message(
            f"✅ Слово `{word}` добавлено в фильтр!",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            f"⚠️ Слово `{word}` уже есть в фильтре!",
            ephemeral=True
        )

@bot.tree.command(name="remove_word", description="Удалить слово из фильтра брейнрота")
@app_commands.describe(word="Слово для удаления из фильтра")
async def remove_word(interaction: discord.Interaction, word: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ Только администраторы могут использовать эту команду!",
            ephemeral=True
        )
        return
    
    word_lower = word.lower()
    if word_lower in BRAINROT_WORDS:
        BRAINROT_WORDS.remove(word_lower)
        await interaction.response.send_message(
            f"✅ Слово `{word}` удалено из фильтра!",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            f"⚠️ Слово `{word}` не найдено в фильтре!",
            ephemeral=True
        )

@bot.tree.command(name="check_role", description="Проверить текущую роль для просмотра скрытых сообщений")
async def check_role(interaction: discord.Interaction):
    role_id = get_viewer_role_id(interaction.guild.id)
    
    if role_id:
        role = interaction.guild.get_role(role_id)
        if role:
            await interaction.response.send_message(
                f"👁️ Текущая роль для просмотра: {role.mention}",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "⚠️ Роль была удалена. Установите новую командой /role",
                ephemeral=True
            )
    else:
        await interaction.response.send_message(
            "❌ Роль не установлена. Используйте /role для установки.",
            ephemeral=True
        )

@bot.tree.command(name="stats", description="Статистика скрытых сообщений")
async def stats(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ Только администраторы могут использовать эту команду!",
            ephemeral=True
        )
        return
    
    total_hidden = len(hidden_messages)
    
    embed = discord.Embed(
        title="📊 Статистика фильтра",
        color=discord.Color.purple()
    )
    embed.add_field(name="Скрыто сообщений (за сессию)", value=str(total_hidden), inline=True)
    embed.add_field(name="Слов в фильтре", value=str(len(BRAINROT_WORDS)), inline=True)
    
    role_id = get_viewer_role_id(interaction.guild.id)
    if role_id:
        role = interaction.guild.get_role(role_id)
        role_text = role.mention if role else "Удалена"
        embed.add_field(name="Роль просмотра", value=role_text, inline=True)
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

if __name__ == "__main__":
    TOKEN = "MTQ2NjcyNDQ0Mzg3NDM5ODM1NA.GhkGR6._Yos1vJtJ3DIybrGBRqKbdalVrMZ6p3tYRcQY8"
    bot.run(TOKEN)