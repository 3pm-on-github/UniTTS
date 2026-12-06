import subprocess, random, requests, os, platform, base64
from gtts import gTTS # type: ignore
sfx_list = {
    "MI BOMBO": "mibombo.mp3",
    "fish": "fish.mp3",
    "Hi! I'm the Joke-Explainer 7000, and I'm here to be your guide.": "welcome.mp3",
    "and i was like": "andiwaslike.mp3",
    "penis": "penis.mp3",
    "penis penis penis penis penis penis": "penisx6.mp3",
    "oh": "oh.mp3",
    "oh (slowed + reverb)": "ohremix.mp3",
    "and i was like (slowed + reverb)": "andiwaslikeremix.mp3",
    "penis penis penis penis penis penis (slowed + reverb)": "remixx6.mp3",
    "penis (slowed + reverb)": "remix.mp3"
}

def generate_tts(message, voice, filename):
    for item in sfx_list:
        if message == item:
            os.system(f"cp assets/audio/{sfx_list[item]} {filename}")
            return
    if voice["type"] == "gtts":
        tts = gTTS(message, lang=voice["language"])
        tts.save(filename)
    elif voice["type"] == "sam":
        pitch = str(voice["pitch"])
        speed = str(voice["speed"])
        mouth = str(voice["mouth"])
        throat = str(voice["throat"])
        randomnum = random.randint(0, 999)
        executable = ""
        if os.name == "nt": executable = "./assets/executables/sam.exe"
        elif platform.machine() == "arm64" or platform.machine() == "aarch64":
            executable = "./assets/executables/sam-arm"
            os.system(f"chmod +x {executable}")
        else:
            executable = "./assets/executables/sam"
            os.system(f"chmod +x {executable}")
        subprocess.run([
            executable,
            "-wav", str(randomnum)+".wav",
            message,
            "-pitch", str(pitch),
            "-speed", str(speed),
            "-mouth", str(mouth),
            "-throat", str(throat),
        ])
        os.system(f"ffmpeg -i {str(randomnum)}.wav -af \"volume=0.5\" -b:a 320k {filename}")
        os.system(f"rm {str(randomnum)}.wav")
    elif voice["type"] == "ms-sam":
        randomnum = random.randint(0, 999)
        pitch = str(voice["pitch"])
        speed = str(voice["speed"])
        r = requests.get(f"https://samtts.com/api/demo/sapi4-tts?text={message}&voice=Sam&pitch={str(pitch)}&speed={str(speed)}")
        open(str(randomnum)+".wav", "wb").write(r.content)
        os.system(f"ffmpeg -i {str(randomnum)}.wav -af \"volume=1.0\" -b:a 320k {filename}")
        os.system(f"rm {str(randomnum)}.wav")
    elif voice["type"] == "tiktok-tts":
        payload = {
            "text": message,
            "voice": voice["speaker"]
        }
        r = requests.post(
            "https://tiktok-tts.weilnet.workers.dev/api/generation",
            json=payload,
        )
        r.raise_for_status()
        open(filename, "wb").write(base64.b64decode(r.json()["data"]))