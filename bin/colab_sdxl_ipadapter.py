from google.colab import drive
import os
import re
import sys
import time
import subprocess
import shutil

print("=" * 65)
print("   SDXL + IP-Adapter Plus (Face) Server Setup")
print("   (Photorealistic Face Consistency, Zero OOM, ~25s per image)")
print("=" * 65)

# 1. Mount Google Drive
print("\n[1/5] Mounting Google Drive...")
drive.mount('/content/drive')

# 2. Setup Google Drive Folders for Permanent Caching
drive_base = '/content/drive/MyDrive/ComfyUI_SDXL'
for folder in ['checkpoints', 'vae', 'ipadapter', 'clip_vision', 'input', 'output']:
    os.makedirs(f'{drive_base}/models/{folder}', exist_ok=True)

# 3. Install System Tools & ComfyUI + IP-Adapter Plus
print("\n[2/5] Setting up ComfyUI and IP-Adapter Plus...")
os.system("apt-get update -qq && apt-get install -y -qq aria2 psmisc wget > /dev/null 2>&1")

if not os.path.exists('/content/ComfyUI'):
    os.system("git clone https://github.com/comfyanonymous/ComfyUI.git /content/ComfyUI")
    os.system(f"{sys.executable} -m pip install -q -r /content/ComfyUI/requirements.txt")

custom_nodes = '/content/ComfyUI/custom_nodes'
os.makedirs(custom_nodes, exist_ok=True)

ipadapter_dir = f'{custom_nodes}/ComfyUI_IPAdapter_plus'
if not os.path.exists(ipadapter_dir):
    os.system(f"git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus.git {ipadapter_dir}")

manager_dir = f'{custom_nodes}/ComfyUI-Manager'
if not os.path.exists(manager_dir):
    os.system(f"git clone https://github.com/ltdrdata/ComfyUI-Manager.git {manager_dir}")

# 4. Download Models directly to Drive (Skips if already present)
print("\n[3/5] Checking models in Google Drive...")
models_to_fetch = [
    # 1. RealVisXL V4.0 (The pinnacle of photorealistic skin, lighting, and anatomy in SDXL)
    (
        f'{drive_base}/models/checkpoints/RealVisXL_V4.0.safetensors',
        'https://huggingface.co/SG161222/RealVisXL_V4.0/resolve/main/RealVisXL_V4.0.safetensors',
        'RealVisXL V4.0 Base (~6.6 GB)'
    ),
    # 2. SDXL VAE FP16 Fix
    (
        f'{drive_base}/models/vae/sdxl.vae.safetensors',
        'https://huggingface.co/madebyollin/sdxl-vae-fp16-fix/resolve/main/sdxl.vae.safetensors',
        'SDXL VAE Fix (~335 MB)'
    ),
    # 3. IP-Adapter Plus Face (SDXL)
    (
        f'{drive_base}/models/ipadapter/ip-adapter-plus-face_sdxl_vit-h.safetensors',
        'https://huggingface.co/h94/IP-Adapter/resolve/main/sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors',
        'IP-Adapter Plus Face SDXL (~800 MB)'
    ),
    # 4. CLIP-Vision (ViT-H-14 for high-fidelity face geometry encoding)
    (
        f'{drive_base}/models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors',
        'https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors',
        'CLIP-Vision ViT-H (~2.5 GB)'
    )
]

for dest_path, url, desc in models_to_fetch:
    filename = os.path.basename(dest_path)
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000000:
        print(f"[OK] {desc} already saved in Google Drive.")
    else:
        print(f"Downloading {desc} via high-speed aria2...")
        os.makedirs('/content/dl', exist_ok=True)
        subprocess.run(['aria2c', '-q', '-x16', '-s16', '-c', '-d', '/content/dl', '-o', filename, url], check=True)
        shutil.copy(f'/content/dl/{filename}', dest_path)
        os.remove(f'/content/dl/{filename}')
        print(f"[OK] Saved {desc} to Google Drive.")

# 5. Link Models to Local ComfyUI (Zero download, takes 1 second)
print("\n[4/5] Linking models into local ComfyUI...")
for sub in ['checkpoints', 'vae', 'ipadapter', 'clip_vision']:
    local_dir = f'/content/ComfyUI/models/{sub}'
    os.makedirs(local_dir, exist_ok=True)
    os.system(f'ln -sf {drive_base}/models/{sub}/* {local_dir}/ 2>/dev/null')

# 6. Launch ComfyUI and Cloudflare Tunnel
print("\n[5/5] Launching server...")
os.system("wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb")
os.system("dpkg -i cloudflared-linux-amd64.deb > /dev/null 2>&1")

os.system("fuser -k 8188/tcp > /dev/null 2>&1")
os.system("pkill -9 -f cloudflared > /dev/null 2>&1")
time.sleep(2)

os.system(f"nohup {sys.executable} /content/ComfyUI/main.py --listen 0.0.0.0 --port 8188 > /tmp/comfyui.log 2>&1 &")

# Wait for local server
for _ in range(30):
    time.sleep(1)
    try:
        import urllib.request
        res = urllib.request.urlopen("http://127.0.0.1:8188/system_stats", timeout=2)
        if res.getcode() == 200:
            break
    except Exception:
        pass

# Start Cloudflare Tunnel
os.system("rm -f /tmp/tunnel.log")
os.system("nohup cloudflared tunnel --url http://127.0.0.1:8188 --logfile /tmp/tunnel.log > /dev/null 2>&1 &")

tunnel_url = None
for _ in range(40):
    if os.path.exists('/tmp/tunnel.log'):
        with open('/tmp/tunnel.log', 'r') as f:
            matches = re.findall(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com', f.read())
            if matches:
                tunnel_url = matches[0]
                break
    time.sleep(1)

if tunnel_url:
    print("\n" + "=" * 60)
    print(tunnel_url)
    print("=" * 60 + "\n")
else:
    print("Could not retrieve tunnel URL. Check /tmp/tunnel.log")

while True:
    time.sleep(60)
