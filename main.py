import discord, json, os, re, sys, time, traceback, signal, asyncio
import aigen
import dotenv # type: ignore
from collections import deque
from discord import app_commands
from tts_gen import generate_tts

dotenv.load_dotenv()
bot = discord.Client(intents=discord.Intents.all())
tree = app_commands.CommandTree(bot)
channel_id = 1538606759176970343
guild_id = 1538606758241636474
voice_channel = None
vc = None
queue = deque()
language_choices = []
speaker_choices = []
langs = {"de":"German","en":"English","es":"Spanish","fi":"Finnish","fr":"French","hu":"Hungarian","id":"Indonesian","is":"Icelandic","it":"Italian","ja":"Japanese","ko":"Korean","lt":"Lithuanian","ne":"Nepali","nl":"Dutch","no":"Norwegian","pa":"Punjabi (Gurmukhi)","pl":"Polish","pt-PT":"Portuguese (Portugal)","ro":"Romanian","ru":"Russian","sv":"Swedish","tr":"Turkish","uk":"Ukrainian","vi":"Vietnamese","zh-CN":"Chinese (Simplified)"}
speakers = {"en_male_grinch": "Trickster", "en_us_002": "Jessie", "es_mx_002": "Warm", "en_male_funny": "Wacky", "en_us_ghostface": "Scream", "en_female_samc": "Empathetic", "en_male_wizard": "Wizard", "en_female_ht_f08_wonderful_world": "Dramatic", "en_female_richgirl": "Bestie", "en_male_grinch": "Trickster", "fr_001": "French - Male 1", "fr_002": "French - Male 2", "es_002": "Spanish (Spain) - Male", "es_mx_002": "Spanish MX - Male", "br_001": "Portuguese BR - Female 1", "br_005": "Portuguese BR - Male", "de_001": "German - Female", "de_002": "German - Male", "id_001": "Indonesian - Female", "jp_001": "Japanese - Female 1", "jp_006": "Japanese - Male", "BV075_streaming": "Vietnamese - Male", "en_female_f08_warmy_breeze": "Warmy Breeze", "en_male_sing_funny_it_goes_up": "It Goes Up", "en_male_m2_xhxs_m03_silly": "Chipmunk"}
for lang_code, lang_name in langs.items():
    language_choices.append(app_commands.Choice(name=lang_name, value=lang_code))
for speaker_code, speaker_name in speakers.items():
    speaker_choices.append(app_commands.Choice(name=speaker_name, value=speaker_code))

class KillEveryoneError(Exception):
    """Kill Everyone"""
    pass

def read_data():
    return json.load(open("data.json", "rb"))

def write_data(data):
    return open("data.json", "w").write(json.dumps(data))

def filter(message, msg):
    for mention in msg.mentions:
        name = mention.nick or mention.global_name
        try:
            message = re.sub(rf"<@!?{mention.id}>", name, message)
        except TypeError:
            pass
    message = re.sub(r"\[([^\]]+)\]\(https://\S+\)", r"\1", message)
    message = re.sub(r"https://\S+", "", message)
    message = re.sub(r"<t:\d+:\w+>", "", message)
    message = re.sub(r"<:\w+:\d+>", "", message)
    message = re.sub(r"<a:\w+:\d+>", "", message)
    message = message.encode("ascii", "ignore").decode("ascii")
    return message

async def _connect_to_vc():
    global vc
    vc = await voice_channel.connect()
    return vc

def _play_next(error=None):
    if error:
        print(f"Playback error: {error}")
    if queue:
        msg = queue.popleft()
        filename = f"{msg.id}.mp3"
        voice = read_data()["user_settings"][str(msg.author.id)]["voice"]
        message = msg.content[1:].strip() if msg.content.startswith("$") else msg.content.strip()
        if message.startswith("https://"): return
        message = filter(message, msg)
        if not message: return
        generate_tts(message, voice, filename)
        def after(error):
            if error:
                print(f"Playback error: {error}")
            try:
                os.remove(filename)
            except Exception as e:
                print(f"Failed to remove {filename}: {e}")
            _play_next()
        try:
            vc.play(discord.FFmpegPCMAudio(source=filename), after=after)
        except discord.errors.ClientException:
            asyncio.run_coroutine_threadsafe(_connect_to_vc(), bot.loop).result()
            vc.play(discord.FFmpegPCMAudio(source=filename), after=after)

async def shutdown():
    await bot.close()

def handle_stop_signal(sig, frame):
    print("Shutting down...")
    for vc in bot.voice_clients:
        asyncio.create_task(vc.disconnect(force=True))
    asyncio.get_event_loop().call_later(2, lambda: exit(0))

@bot.event
async def on_ready():
    global vc, voice_channel
    await bot.http.get_global_commands(bot.application_id)
    await tree.sync()
    for f in os.listdir():
        if f.endswith(".mp3") or f.startswith("core.") or f.endswith(".jpg"):
            try:
                os.remove(f)
            except Exception:
                pass
    print("StarTTS is online!")
    guild = bot.get_guild(guild_id)
    voice_channel = guild.get_channel(channel_id)
    vc = await voice_channel.connect()

@bot.event
async def on_error(event, *args, **kwargs):
    exc_type, exc_value, _ = sys.exc_info()
    filename = str(time.time_ns())+".txt"
    if not "logs" in os.listdir():
        os.mkdir("logs")
    traceback.print_exc(file=open(f"logs/{filename}", "w"))
    await voice_channel.send(f"<@932666698438418522> yo twin, {exc_type.__name__}: {exc_value}\ni printed a log in logs/{filename} if you want\nalso heres a burger", file=discord.File("assets/burger.png"))

@tree.error
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    exc = error.original if isinstance(error, discord.app_commands.CommandInvokeError) else error
    if type(exc).__name__ != "KillEveryoneError":
        filename = str(time.time_ns()) + ".txt"
        os.makedirs("logs", exist_ok=True)
        traceback.print_exception(type(exc), exc, exc.__traceback__, file=open(f"logs/{filename}", "w"))
        await voice_channel.send(
            f"<@932666698438418522> yo twin, {type(exc).__name__}: {exc}\n"
            f"i printed a log in logs/{filename} if you want\nalso heres a burger",
            file=discord.File("assets/burger.png"),
        )
    else:
        await voice_channel.send(
            "i killed everyone\nalso heres a burger",
            file=discord.File("assets/burger.png"),
        )

@bot.event
async def on_message(msg):
    global vc
    if msg.author.bot or msg.channel.id != channel_id or not vc:
        return
    data = read_data()
    if str(msg.author.id) not in data["user_settings"]:
        data["user_settings"][str(msg.author.id)] = {
            "always_speak": False,
            "voice": {
                "type": "gtts",
                "language": "en",
                "pitch": 64,
                "speed": 72,
                "mouth": 128,
                "throat": 128
            }
        }
        write_data(data)

    always_speak = data["user_settings"][str(msg.author.id)]["always_speak"]
    if msg.content.startswith("$") or always_speak:
        if len(msg.content) > 300:
            await msg.channel.send(f"<@{msg.author.id}> Your message is too long! (Max 300 Characters)")
            return
        if vc.is_playing():
            queue.append(msg)
        else:
            filename = f"{msg.id}.mp3"
            voice = data["user_settings"][str(msg.author.id)]["voice"]
            message = msg.content[1:].strip() if msg.content.startswith("$") else msg.content.strip()
            if message.startswith("https://"): return
            message = filter(message, msg)
            if not message or not any(c.isalpha() for c in message): return
            generate_tts(message, voice, filename)
            def after(error):
                if error:
                    print(f"Playback error: {error}")
                try:
                    os.remove(filename)
                except Exception as e:
                    print(f"Failed to remove {filename}: {e}")
                _play_next()
            if not vc.is_playing():
                try:
                    vc.play(discord.FFmpegPCMAudio(source=filename), after=after)
                except discord.errors.ClientException:
                    vc = await _connect_to_vc()
                    vc.play(discord.FFmpegPCMAudio(source=filename), after=after)
            else:
                queue.append(msg)

@tree.command(name="ping", description="Ping...")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"Pong! {round(bot.latency*1000)}ms")

@tree.command(name="killeveryone", description="KillEveryone")
async def killeveryone(interaction: discord.Interaction):
    await interaction.response.send_message("Killed everyone", ephemeral=True)
    raise KillEveryoneError("Everyone died")

@tree.command(name="skip-tts", description="Skip the current TTS.")
async def skip_tts(interaction: discord.Interaction):
    if vc.is_playing():
        vc.stop()
        await interaction.response.send_message("Skipped the TTS")
    else:
        await interaction.response.send_message("no TTS is playing you dummy dum dum")

@tree.command(name="aiask", description="Ask an AI (locally hosted) a question!")
async def aiask(interaction: discord.Interaction, prompt: str):
    await interaction.response.defer()
    result = aigen.generate(prompt)
    await interaction.edit_original_response(content=f"The AI replied:\n{result}")

@tree.command(name="aiimg", description="Generate an image with a (locally hosted) AI!")
async def aiimg(interaction: discord.Interaction, prompt: str):
    await interaction.response.defer()
    result = aigen.generate(prompt, True)
    await interaction.edit_original_response(content="The AI generated:", attachments=[discord.File(result)])
    os.remove(result)

@tree.command(name="aidesc", description="Describe an image with a (locally hosted) AI!")
async def aidesc(interaction: discord.Interaction, image: discord.Attachment):
    await interaction.response.defer()
    filename = f"{image.filename}"
    await image.save(filename)
    result = aigen.describe(filename)
    await interaction.edit_original_response(content=f"The AI described:\n{result}")
    os.remove(filename)

@tree.command(name="set-voice", description="Sets your voice settings")
@app_commands.describe(
    always_speak="Always speak when you send a message",
    tts="Text To Speech system",
    speaker="Tiktok TTS Speaker (optional)",
    language="Google TTS Voice Language (optional)",
    pitch="Voice Pitch (max 192) (optional)",
    speed="Voice Speed (max 192) (optional)",
    mouth="SAM Voice Mouth (max 192) (optional)",
    throat="SAM Voice Throat (max 192) (optional)"
)
@app_commands.choices(
    tts=[
        app_commands.Choice(name="Google TTS", value="gtts"),
        app_commands.Choice(name="Tiktok TTS", value="tiktok-tts"),
        app_commands.Choice(name="SAM (C64)", value="sam"),
        app_commands.Choice(name="Microsoft SAM", value="ms-sam")
    ],
    speaker=speaker_choices,
    language=language_choices
)
async def set_voice(
    interaction: discord.Interaction,
    always_speak: bool,
    tts: app_commands.Choice[str],
    speaker: app_commands.Choice[str] = "en_us_002",
    language: app_commands.Choice[str] = "en",
    pitch: int = 255,
    speed: int = 255,
    mouth: int = 128,
    throat: int = 128
):
    if pitch == 255:
        match tts.value:
            case "sam":
                pitch = 64
            case "ms-sam":
                pitch = 100
    if speed == 255:
        match tts.value:
            case "sam":
                speed = 72
            case "ms-sam":
                speed = 150
    data = read_data()
    data["user_settings"][str(interaction.user.id)] = {
        "always_speak": always_speak,
        "voice": {
            "type": tts.value,
            "speaker": speaker.value if speaker != "en_us_002" else "en_us_002",
            "language": language.value if language != "en" else "en",
            "pitch": min(pitch, 192),
            "speed": min(speed, 192),
            "mouth": min(mouth, 192),
            "throat": min(throat, 192)
        }
    }
    write_data(data)
    await interaction.response.send_message("Updated settings!", ephemeral=True)

signal.signal(signal.SIGTERM, handle_stop_signal)
signal.signal(signal.SIGINT, handle_stop_signal)
bot.run(os.getenv("BOT_TOKEN"))
