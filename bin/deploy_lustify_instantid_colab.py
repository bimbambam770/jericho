#!/usr/bin/env python3
"""
Deploy and run ComfyUI + InstantID + IP-Adapter + Realistic Vision on Colab T4.
Sequentially implements the downloaded notebook: ComfyUI_Lustify_InstantID_Colab.ipynb
"""

import os
import subprocess
import sys
import time

LOCAL_ROOT = "/content/ComfyUI"

print("=" * 65)
print("  Deploying ComfyUI + InstantID + IP-Adapter Suite on Colab T4")
print("=" * 65)

# 1. System packages
print("\n[1/6] Installing system tools (aria2, psmisc)...")
subprocess.run(["apt-get", "update", "-qq"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["apt-get", "install", "-y", "-qq", "aria2", "psmisc", "wget"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# 2. Clone ComfyUI & install requirements
print("\n[2/6] Setting up ComfyUI core...")
if not os.path.exists(LOCAL_ROOT):
    print("  Cloning ComfyUI...")
    subprocess.run(["git", "clone", "https://github.com/comfyanonymous/ComfyUI.git", LOCAL_ROOT], check=True)
else:
    print("  ComfyUI already cloned.")

print("  Installing ComfyUI requirements...")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", f"{LOCAL_ROOT}/requirements.txt"], check=False)

# 3. Custom Nodes Installation
print("\n[3/6] Installing Custom Nodes...")
nodes = {
    "ComfyUI-Manager": "https://github.com/ltdrdata/ComfyUI-Manager",
    "ComfyUI_InstantID": "https://github.com/cubiq/ComfyUI_InstantID",
    "ComfyUI_IPAdapter_plus": "https://github.com/cubiq/ComfyUI_IPAdapter_plus",
    "ComfyUI-Impact-Pack": "https://github.com/ltdrdata/ComfyUI-Impact-Pack",
    "comfyui_controlnet_aux": "https://github.com/Fannovel16/comfyui_controlnet_aux",
    "ComfyUI-Custom-Scripts": "https://github.com/pythongosssss/ComfyUI-Custom-Scripts",
}

custom_nodes_dir = f"{LOCAL_ROOT}/custom_nodes"
os.makedirs(custom_nodes_dir, exist_ok=True)

for name, url in nodes.items():
    dest = os.path.join(custom_nodes_dir, name)
    if not os.path.exists(dest):
        print(f"  Cloning {name}...")
        subprocess.run(["git", "clone", "--depth", "1", url, dest], check=False)
    else:
        print(f"  {name} already installed.")

# 4. Python Packages
print("\n[4/6] Installing Python dependencies (InsightFace, ONNX, Impact Pack requirements)...")
pkgs = [
    "insightface",
    "onnxruntime-gpu",
    "opencv-python-headless",
    "piexif",
    "segment-anything",
    "scikit-image"
]
subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + pkgs, check=False)

# 5. Model Downloads
print("\n[5/6] Downloading models (InstantID, AntelopeV2, IP-Adapter, Realistic Vision)...")

def download_file(url, dest_path, desc):
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000000:
        print(f"  ✓ {desc} already exists ({os.path.getsize(dest_path) / 1e6:.1f} MB).")
        return
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    print(f"  Downloading {desc}...")
    tmp = dest_path + ".tmp"
    cmd = ["aria2c", "-q", "-x16", "-s16", "-c", "-o", os.path.basename(tmp), "-d", os.path.dirname(tmp), url]
    res = subprocess.run(cmd)
    if res.returncode == 0 and os.path.exists(tmp):
        os.rename(tmp, dest_path)
        print(f"  ✓ Successfully downloaded {desc}")
    else:
        subprocess.run(["wget", "-q", "-c", "-O", dest_path, url])
        if os.path.exists(dest_path):
            print(f"  ✓ (wget) Downloaded {desc}")
        else:
            print(f"  ❌ Failed downloading {desc}")

# InstantID models
download_file(
    "https://huggingface.co/InstantX/InstantID/resolve/main/ip-adapter.bin",
    f"{LOCAL_ROOT}/models/instantid/ip-adapter.bin",
    "InstantID ip-adapter.bin (~1.4 GB)"
)

download_file(
    "https://huggingface.co/InstantX/InstantID/resolve/main/ControlNetModel/diffusion_pytorch_model.safetensors",
    f"{LOCAL_ROOT}/models/controlnet/instantid_controlnet.safetensors",
    "InstantID ControlNet (~2.5 GB)"
)

# AntelopeV2 InsightFace models
antelope_files = {
    "1k3d68.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/1k3d68.onnx",
    "2d106det.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/2d106det.onnx",
    "genderage.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/genderage.onnx",
    "glintr100.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/glintr100.onnx",
    "scrfd_10g_bnkps.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/scrfd_10g_bnkps.onnx",
}

for fname, url in antelope_files.items():
    download_file(
        url,
        f"{LOCAL_ROOT}/models/insightface/models/antelopev2/{fname}",
        f"antelopev2/{fname}"
    )

# SD 1.5 IP-Adapter models
download_file(
    "https://huggingface.co/h94/IP-Adapter/resolve/main/models/ip-adapter-plus-face_sd15.safetensors",
    f"{LOCAL_ROOT}/models/ipadapter/ip-adapter-plus-face_sd15.safetensors",
    "SD1.5 IP-Adapter Plus Face (~130 MB)"
)

download_file(
    "https://huggingface.co/h94/IP-Adapter/resolve/main/sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors",
    f"{LOCAL_ROOT}/models/ipadapter/ip-adapter-plus-face_sdxl_vit-h.safetensors",
    "SDXL IP-Adapter Plus Face (~800 MB)"
)

download_file(
    "https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors",
    f"{LOCAL_ROOT}/models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors",
    "CLIP-Vision ViT-H (~2.5 GB)"
)

# Base Checkpoints & VAE
download_file(
    "https://huggingface.co/SG161222/Realistic_Vision_V6.0_B1_noVAE/resolve/main/Realistic_Vision_V6.0_NV_B1.safetensors",
    f"{LOCAL_ROOT}/models/checkpoints/realisticVision_v60B1.safetensors",
    "Realistic Vision V6.0 B1 (~4.2 GB)"
)

download_file(
    "https://huggingface.co/stabilityai/sd-vae-ft-mse-original/resolve/main/vae-ft-mse-840000-ema-pruned.safetensors",
    f"{LOCAL_ROOT}/models/vae/vae-ft-mse-840000-ema-pruned.safetensors",
    "SD1.5 MSE VAE (~334 MB)"
)

# SDXL Checkpoint
download_file(
    "https://huggingface.co/SG161222/RealVisXL_V4.0/resolve/main/RealVisXL_V4.0.safetensors",
    f"{LOCAL_ROOT}/models/checkpoints/RealVisXL_V4.0.safetensors",
    "RealVisXL V4.0 (~6.9 GB)"
)

# 6. Launch ComfyUI & Cloudflare Tunnel
print("\n[6/6] Launching ComfyUI & Cloudflare Tunnel...")
# Install cloudflared if not present
if not os.path.exists("/usr/local/bin/cloudflared") and not os.path.exists("/usr/bin/cloudflared"):
    subprocess.run(["wget", "-q", "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb", "-O", "/tmp/cloudflared.deb"])
    subprocess.run(["dpkg", "-i", "/tmp/cloudflared.deb"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

subprocess.run(["fuser", "-k", "8188/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["pkill", "-9", "-f", "cloudflared"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)

comfy_log = open("/tmp/comfyui.log", "w")
comfy_proc = subprocess.Popen(
    [sys.executable, f"{LOCAL_ROOT}/main.py", "--listen", "0.0.0.0", "--port", "8188", "--lowvram"],
    stdout=comfy_log,
    stderr=subprocess.STDOUT,
    start_new_session=True
)
print("  ComfyUI process started (PID:", comfy_proc.pid, ")")
print("  Waiting 15 seconds for initialization...")
time.sleep(15)

# Start Cloudflare tunnel
tunnel_log_path = "/tmp/tunnel.log"
if os.path.exists(tunnel_log_path):
    os.remove(tunnel_log_path)

tunnel_proc = subprocess.Popen(
    ["cloudflared", "tunnel", "--url", "http://127.0.0.1:8188"],
    stdout=open(tunnel_log_path, "w"),
    stderr=subprocess.STDOUT,
    start_new_session=True
)

tunnel_url = None
for _ in range(30):
    time.sleep(1)
    if os.path.exists(tunnel_log_path):
        with open(tunnel_log_path, "r") as f:
            content = f.read()
            import re
            match = re.search(r"https://[-a-zA-Z0-9_.]+\.trycloudflare\.com", content)
            if match:
                tunnel_url = match.group(0)
                break

if tunnel_url:
    print("\n" + "=" * 65)
    print(f"🎉 TUNNEL READY: {tunnel_url}")
    print("=" * 65)
    with open("/tmp/tunnel_url.txt", "w") as f:
        f.write(tunnel_url)
else:
    print("⚠️ Tunnel started, check /tmp/tunnel.log for URL")
