from google.colab import drive
import os
import re
import sys
import time

print("=" * 65)
print("   FLUX.1-dev Fast-Start (Google Drive Linked, Free T4)")
print("=" * 65)

# 1. Mount Google Drive
print("\n[1/5] Mounting Google Drive...")
drive.mount('/content/drive')

# 2. Install System Tools & Python Dependencies
print("\n[2/5] Installing dependencies and GGUF runtime...")
os.system("apt-get update -qq && apt-get install -y -qq psmisc wget > /dev/null 2>&1")
os.system(f"{sys.executable} -m pip install -q --upgrade pip")
os.system(f"{sys.executable} -m pip install -q gguf sentencepiece protobuf aiohttp")

# 3. Clone ComfyUI Core & Nodes if missing
print("\n[3/5] Setting up ComfyUI and custom nodes...")
if not os.path.exists('/content/ComfyUI'):
    os.system("git clone https://github.com/comfyanonymous/ComfyUI.git /content/ComfyUI")
    os.system(f"{sys.executable} -m pip install -q -r /content/ComfyUI/requirements.txt")

custom_nodes_dir = '/content/ComfyUI/custom_nodes'
os.makedirs(custom_nodes_dir, exist_ok=True)

gguf_node_dir = os.path.join(custom_nodes_dir, 'ComfyUI-GGUF')
if not os.path.exists(gguf_node_dir):
    os.system(f"git clone https://github.com/city96/ComfyUI-GGUF.git {gguf_node_dir}")
os.system(f"{sys.executable} -m pip install -q -r {gguf_node_dir}/requirements.txt")

manager_dir = os.path.join(custom_nodes_dir, 'ComfyUI-Manager')
if not os.path.exists(manager_dir):
    os.system(f"git clone https://github.com/ltdrdata/ComfyUI-Manager.git {manager_dir}")

# 4. Instant Symlinks from Google Drive
print("\n[4/5] Linking models directly from Google Drive (Zero download)...")
os.chdir('/content/ComfyUI')
os.makedirs('models/unet', exist_ok=True)
os.makedirs('models/clip', exist_ok=True)
os.makedirs('models/vae', exist_ok=True)

drive_base = '/content/drive/MyDrive/ComfyUI_Models'

# Auto-detect path if placed directly in MyDrive or ComfyUI_Models
if not os.path.exists(drive_base):
    for candidate in ['/content/drive/MyDrive/models', '/content/drive/MyDrive']:
        if os.path.exists(os.path.join(candidate, 'unet')):
            drive_base = candidate
            break

print(f"Using models directory from Drive: {drive_base}")

# Symlink all models
os.system(f"ln -sf {drive_base}/unet/* /content/ComfyUI/models/unet/ 2>/dev/null")
os.system(f"ln -sf {drive_base}/clip/* /content/ComfyUI/models/clip/ 2>/dev/null")
os.system(f"ln -sf {drive_base}/vae/* /content/ComfyUI/models/vae/ 2>/dev/null")

# Print found files
print("Linked UNet models:", os.listdir('models/unet'))
print("Linked CLIP models:", os.listdir('models/clip'))
print("Linked VAE models:",  os.listdir('models/vae'))

# 5. Install Cloudflared & Launch ComfyUI
print("\n[5/5] Launching server...")
os.system("wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb")
os.system("dpkg -i cloudflared-linux-amd64.deb > /dev/null 2>&1")

os.system("fuser -k 8188/tcp > /dev/null 2>&1")
os.system("pkill -9 -f cloudflared > /dev/null 2>&1")
time.sleep(2)

os.system(f"nohup {sys.executable} /content/ComfyUI/main.py --listen 0.0.0.0 --port 8188 --lowvram > /tmp/comfyui.log 2>&1 &")

# Verify local ComfyUI & UnetLoaderGGUF
print("Verifying ComfyUI and GGUF node...")
verified = False
for attempt in range(40):
    time.sleep(2)
    try:
        import urllib.request
        import json
        res = urllib.request.urlopen("http://127.0.0.1:8188/object_info/UnetLoaderGGUF", timeout=3)
        data = json.loads(res.read().decode('utf-8'))
        if "UnetLoaderGGUF" in data:
            verified = True
            print("[VERIFIED] UnetLoaderGGUF is active and recognized!")
            break
    except Exception:
        pass

if not verified:
    print("[WARNING] UnetLoaderGGUF not yet verified. Last 20 lines of /tmp/comfyui.log:")
    if os.path.exists('/tmp/comfyui.log'):
        with open('/tmp/comfyui.log') as f:
            lines = f.readlines()
            print("".join(lines[-20:]))

# Start Cloudflare Tunnel
print("Starting Cloudflare tunnel...")
os.system("rm -f /tmp/tunnel.log")
os.system("nohup cloudflared tunnel --url http://127.0.0.1:8188 --logfile /tmp/tunnel.log > /dev/null 2>&1 &")

tunnel_url = None
for _ in range(40):
    if os.path.exists('/tmp/tunnel.log'):
        with open('/tmp/tunnel.log', 'r') as f:
            content = f.read()
            matches = re.findall(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com', content)
            if matches:
                tunnel_url = matches[0]
                break
    time.sleep(1)

if tunnel_url:
    print("\n" + "=" * 65)
    print("SUCCESS! YOUR FAST FLUX SERVER IS ONLINE:")
    print("   " + tunnel_url)
    print("=" * 65 + "\n")
    print("Copy the URL above and paste it back into your chat/terminal.")
else:
    print("Check /tmp/tunnel.log:")
    if os.path.exists('/tmp/tunnel.log'):
        with open('/tmp/tunnel.log') as f:
            print(f.read())

while True:
    time.sleep(60)
