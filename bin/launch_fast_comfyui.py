import os
import subprocess
import sys
import time
import re

print("=== Setting up Fast ComfyUI ===")
os.chdir('/content')

# 1. Clone ComfyUI
if not os.path.exists('/content/ComfyUI'):
    print("Cloning ComfyUI...")
    os.system("git clone https://github.com/comfyanonymous/ComfyUI.git /content/ComfyUI")
    os.system(f"{sys.executable} -m pip install -q -r /content/ComfyUI/requirements.txt")

# 2. Setup IP-Adapter Plus
custom_nodes = '/content/ComfyUI/custom_nodes'
os.makedirs(custom_nodes, exist_ok=True)
if not os.path.exists(f'{custom_nodes}/ComfyUI_IPAdapter_plus'):
    os.system(f"git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus.git {custom_nodes}/ComfyUI_IPAdapter_plus")

# 3. Symlink existing models from SD-WebUI
os.makedirs('/content/ComfyUI/models/checkpoints', exist_ok=True)
os.makedirs('/content/ComfyUI/models/vae', exist_ok=True)
os.makedirs('/content/ComfyUI/models/ipadapter', exist_ok=True)
os.makedirs('/content/ComfyUI/models/clip_vision', exist_ok=True)

if os.path.exists('/content/stable-diffusion-webui/models/Stable-diffusion'):
    os.system("ln -sf /content/stable-diffusion-webui/models/Stable-diffusion/* /content/ComfyUI/models/checkpoints/ 2>/dev/null")
    print("Linked checkpoints from SD-WebUI:", os.listdir('/content/ComfyUI/models/checkpoints'))

# 4. Fetch IP-Adapter SD 1.5 face model and CLIP-Vision (small, ~1 GB total)
models = [
    ('/content/ComfyUI/models/ipadapter/ip-adapter-full-face_sd15.safetensors',
     'https://huggingface.co/h94/IP-Adapter/resolve/main/models/ip-adapter-full-face_sd15.safetensors',
     'IP-Adapter Full Face SD1.5 (60 MB)'),
    ('/content/ComfyUI/models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors',
     'https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors',
     'CLIP-Vision ViT-H (2.5 GB)'),
    ('/content/ComfyUI/models/vae/vae-ft-mse-840000-ema-pruned.safetensors',
     'https://huggingface.co/stabilityai/sd-vae-ft-mse-original/resolve/main/vae-ft-mse-840000-ema-pruned.safetensors',
     'SD 1.5 VAE MSE (335 MB)')
]

for dest, url, desc in models:
    name = os.path.basename(dest)
    if not os.path.exists(dest) or os.path.getsize(dest) < 1000000:
        print(f"Downloading {desc}...")
        os.system(f"aria2c -q -x16 -s16 -c -d {os.path.dirname(dest)} -o {name} {url}")
        print(f"Downloaded {desc}")
    else:
        print(f"[OK] {desc} present.")

# 5. Cloudflared setup
os.system("wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb")
os.system("dpkg -i cloudflared-linux-amd64.deb > /dev/null 2>&1")
os.system("fuser -k 8188/tcp > /dev/null 2>&1")
os.system("pkill -9 -f cloudflared > /dev/null 2>&1")
time.sleep(2)

# 6. Launch ComfyUI
print("Starting ComfyUI engine...")
os.system(f"nohup {sys.executable} /content/ComfyUI/main.py --listen 0.0.0.0 --port 8188 > /tmp/comfyui.log 2>&1 &")
for _ in range(30):
    time.sleep(1)
    try:
        import urllib.request
        if urllib.request.urlopen("http://127.0.0.1:8188/system_stats", timeout=2).getcode() == 200:
            print("[OK] ComfyUI is up and running!")
            break
    except Exception:
        pass

# 7. Start Tunnel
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
    print(f"\nONLINE_URL:{tunnel_url}\n")
else:
    print("TUNNEL_FAILED")
