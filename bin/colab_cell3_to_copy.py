import os
import re
import subprocess
import time
import urllib.request

print("=== Checking ComfyUI Installation ===")

# 1. Ensure ComfyUI exists
if not os.path.exists('/content/ComfyUI'):
    print("Cloning ComfyUI...")
    os.system('git clone https://github.com/comfyanonymous/ComfyUI.git /content/ComfyUI')
    os.system('pip install -q -r /content/ComfyUI/requirements.txt')
    os.system('pip install -q torch torchvision --upgrade')

# 2. Ensure Custom Nodes exist
custom_nodes_dir = '/content/ComfyUI/custom_nodes'
os.makedirs(custom_nodes_dir, exist_ok=True)

if not os.path.exists(os.path.join(custom_nodes_dir, 'ComfyUI-Manager')):
    print("Installing ComfyUI-Manager...")
    os.system(f'git clone https://github.com/ltdrdata/ComfyUI-Manager.git {custom_nodes_dir}/ComfyUI-Manager')

if not os.path.exists(os.path.join(custom_nodes_dir, 'ComfyUI_IPAdapter_plus')):
    print("Installing IP-Adapter-Plus...")
    os.system(f'git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus.git {custom_nodes_dir}/ComfyUI_IPAdapter_plus')

# 3. Ensure Models exist
os.chdir('/content/ComfyUI')
os.makedirs('models/checkpoints', exist_ok=True)
os.makedirs('models/ipadapter', exist_ok=True)
os.makedirs('models/clip_vision', exist_ok=True)

models_to_check = [
    (
        "models/checkpoints/sd_xl_base_1.0.safetensors",
        "https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors",
        "SDXL Base Model"
    ),
    (
        "models/ipadapter/ip-adapter-plus_sdxl_vit-h.safetensors",
        "https://huggingface.co/h94/IP-Adapter/resolve/main/sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors",
        "IP-Adapter SDXL Plus"
    ),
    (
        "models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors",
        "https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors",
        "CLIP-Vision Encoder"
    )
]

for path, url, label in models_to_check:
    if not os.path.exists(path) or os.path.getsize(path) < 1000000:
        print(f"Downloading {label}...")
        urllib.request.urlretrieve(url, path)
        print(f"Downloaded {label} successfully.")
    else:
        print(f"[OK] {label} already present.")

# 4. Install Cloudflared
os.system('wget -q -nc https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb')
os.system('dpkg -i cloudflared-linux-amd64.deb > /dev/null 2>&1')

# 5. Clean up old processes
os.system('pkill -f "python main.py" > /dev/null 2>&1')
os.system('pkill -f "cloudflared" > /dev/null 2>&1')
time.sleep(2)

# 6. Start ComfyUI in background
print("\nStarting ComfyUI server in background...")
os.system('nohup python main.py --listen 0.0.0.0 --port 8188 > /tmp/comfyui.log 2>&1 &')
time.sleep(8)

# 7. Start Cloudflare Tunnel
print("Starting Cloudflare tunnel...")
os.system('rm -f /tmp/tunnel.log')
os.system('nohup cloudflared tunnel --url http://127.0.0.1:8188 --logfile /tmp/tunnel.log > /dev/null 2>&1 &')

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
    print("SUCCESS! YOUR COMFYUI SERVER IS ONLINE:")
    print("   " + tunnel_url)
    print("=" * 65 + "\n")
else:
    print("Could not auto-detect tunnel URL. Check /tmp/tunnel.log:")
    if os.path.exists('/tmp/tunnel.log'):
        with open('/tmp/tunnel.log', 'r') as f:
            print(f.read())

# Keep cell active so Google Colab maintains the connection
while True:
    time.sleep(60)
