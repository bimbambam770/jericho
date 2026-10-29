import os
import subprocess
import sys
import time
import re

os.chdir('/content')
log = open('/content/setup.log', 'w', buffering=1)

def p(s):
    print(s)
    log.write(s + '\n')
    log.flush()

p("=== 1. Setting up system tools ===")
os.system("apt-get update -qq && apt-get install -y -qq aria2 psmisc wget > /dev/null 2>&1")

p("=== 2. Setting up ComfyUI core ===")
if not os.path.exists('/content/ComfyUI'):
    os.system("git clone https://github.com/comfyanonymous/ComfyUI.git /content/ComfyUI")
    os.system(f"{sys.executable} -m pip install -q -r /content/ComfyUI/requirements.txt")

p("=== 3. Setting up IP-Adapter Plus ===")
custom_nodes = '/content/ComfyUI/custom_nodes'
os.makedirs(custom_nodes, exist_ok=True)
if not os.path.exists(f'{custom_nodes}/ComfyUI_IPAdapter_plus'):
    os.system(f"git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus.git {custom_nodes}/ComfyUI_IPAdapter_plus")

p("=== 4. Downloading SDXL & IP-Adapter models ===")
os.makedirs('/content/ComfyUI/models/checkpoints', exist_ok=True)
os.makedirs('/content/ComfyUI/models/vae', exist_ok=True)
os.makedirs('/content/ComfyUI/models/ipadapter', exist_ok=True)
os.makedirs('/content/ComfyUI/models/clip_vision', exist_ok=True)

models = [
    ('/content/ComfyUI/models/checkpoints/RealVisXL_V4.0.safetensors',
     'https://huggingface.co/SG161222/RealVisXL_V4.0/resolve/main/RealVisXL_V4.0.safetensors',
     'RealVisXL V4.0 Base (6.6 GB)'),
    ('/content/ComfyUI/models/vae/sdxl.vae.safetensors',
     'https://huggingface.co/madebyollin/sdxl-vae-fp16-fix/resolve/main/sdxl.vae.safetensors',
     'SDXL VAE Fix (335 MB)'),
    ('/content/ComfyUI/models/ipadapter/ip-adapter-plus-face_sdxl_vit-h.safetensors',
     'https://huggingface.co/h94/IP-Adapter/resolve/main/sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors',
     'IP-Adapter Plus Face (800 MB)'),
    ('/content/ComfyUI/models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors',
     'https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors',
     'CLIP-Vision ViT-H (2.5 GB)')
]

for dest, url, desc in models:
    name = os.path.basename(dest)
    if not os.path.exists(dest) or os.path.getsize(dest) < 1000000:
        p(f"Downloading {desc}...")
        subprocess.run(['aria2c', '-q', '-x16', '-s16', '-c', '-d', os.path.dirname(dest), '-o', name, url], check=True)
        p(f"Downloaded {desc}")
    else:
        p(f"[OK] {desc} exists.")

p("=== 5. Setting up Cloudflared ===")
os.system("wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb")
os.system("dpkg -i cloudflared-linux-amd64.deb > /dev/null 2>&1")
os.system("fuser -k 8188/tcp > /dev/null 2>&1")
os.system("pkill -9 -f cloudflared > /dev/null 2>&1")
time.sleep(2)

p("=== 6. Starting ComfyUI ===")
os.system(f"nohup {sys.executable} /content/ComfyUI/main.py --listen 0.0.0.0 --port 8188 > /tmp/comfyui.log 2>&1 &")
for _ in range(30):
    time.sleep(1)
    try:
        import urllib.request
        if urllib.request.urlopen("http://127.0.0.1:8188/system_stats", timeout=2).getcode() == 200:
            break
    except Exception:
        pass

p("=== 7. Starting Cloudflare tunnel ===")
os.system("rm -f /tmp/tunnel.log")
os.system("nohup cloudflared tunnel --url http://127.0.0.1:8188 --logfile /tmp/tunnel.log > /dev/null 2>&1 &")

tunnel_url = None
for _ in range(40):
    if os.path.exists('/tmp/tunnel.log'):
        with open('/tmp/tunnel.log') as f:
            m = re.findall(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com', f.read())
            if m:
                tunnel_url = m[0]
                break
    time.sleep(1)

if tunnel_url:
    p(f"ONLINE_URL:{tunnel_url}")
else:
    p("TUNNEL_FAILED")
