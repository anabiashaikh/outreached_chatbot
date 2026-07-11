import subprocess
import time
import re
import sys
import os

print("Starting Cloudflare tunnel...")
process = subprocess.Popen(
    ["cloudflared.exe", "tunnel", "--url", "http://localhost:8000"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

url_found = False
bot_url = ""
try:
    for line in iter(process.stdout.readline, ''):
        sys.stdout.write(line)
        sys.stdout.flush()
        if "trycloudflare.com" in line and not url_found:
            match = re.search(r'(https://[a-zA-Z0-9-]+\.trycloudflare\.com)', line)
            if match:
                bot_url = match.group(1)
                url_found = True
                print(f"\n\n{'='*50}")
                print(f"✅ TUNNEL IS LIVE: {bot_url}")
                print(f"{'='*50}")
                
                env_path = ".env"
                lines = []
                if os.path.exists(env_path):
                    with open(env_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                with open(env_path, "w", encoding="utf-8") as f:
                    found = False
                    for l in lines:
                        if l.startswith("BOT_BASE_URL="):
                            f.write(f"BOT_BASE_URL={bot_url}\n")
                            found = True
                        else:
                            f.write(l)
                    if not found:
                        f.write(f"\nBOT_BASE_URL={bot_url}\n")
                print("✅ .env file updated automatically!")
                print("Aapka server ab stable cloudflare URL pe chal raha hai.")
                print("Aap doosre terminal mein 'pipeline.py' test kar sakte hain.")
                print("Press Ctrl+C to close.")
except KeyboardInterrupt:
    print("Closing tunnel...")
    process.terminate()
