#!/usr/bin/env python3
"""
Complete Production Pipeline for Uncensored SDXL + Lustify / RealVisXL + InstantID + FaceDetailer
Optimized for Google Colab (Tesla T4 GPU, Python 3.13, PyTorch 2.11)
"""

import os
import re
import subprocess
import sys
import time

LOCAL_ROOT = "/content/ComfyUI"

# Civitai API Token (Optional: Enter your token to download Lustify SDXL directly)
CIVITAI_TOKEN = os.environ.get("CIVITAI_TOKEN", "")

print("=" * 70)
print("  Deploying Complete Uncensored SDXL Pipeline on Google Colab (T4)")
print("=" * 70)

# 1. System packages
print("\n[1/6] Installing system tools (aria2, psmisc, wget)...")
subprocess.run(["apt-get", "update", "-qq"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["apt-get", "install", "-y", "-qq", "aria2", "psmisc", "wget"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# 2. Clone ComfyUI Core
print("\n[2/6] Setting up ComfyUI Core...")
if not os.path.exists(LOCAL_ROOT):
    subprocess.run(["git", "clone", "https://github.com/comfyanonymous/ComfyUI.git", LOCAL_ROOT], check=True)
else:
    print("  ComfyUI already present.")

print("  Installing ComfyUI requirements...")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", f"{LOCAL_ROOT}/requirements.txt"], check=False)

# 3. Install Custom Nodes Suite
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

# 4. Python Dependencies for InsightFace, ONNX, and Impact Pack
print("\n[4/6] Installing Python acceleration & analysis libraries...")
pkgs = [
    "insightface",
    "onnxruntime-gpu",
    "opencv-python-headless",
    "piexif",
    "segment-anything",
    "scikit-image",
    "requests"
]
subprocess.run([sys.executable, "-m", "pip", "install", "-q"] + pkgs, check=False)

# 5. Model Downloader Utility
print("\n[5/6] Downloading Model Weights...")

def download_file(url, dest_path, desc, headers=None):
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000000:
        print(f"  ✓ {desc} already exists ({os.path.getsize(dest_path) / 1e6:.1f} MB).")
        return True
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    print(f"  Downloading {desc}...")
    tmp = dest_path + ".tmp"
    cmd = ["aria2c", "-q", "-x16", "-s16", "-c", "-o", os.path.basename(tmp), "-d", os.path.dirname(tmp)]
    if headers:
        for h in headers:
            cmd.extend(["--header", h])
    cmd.append(url)
    res = subprocess.run(cmd)
    if res.returncode == 0 and os.path.exists(tmp):
        os.rename(tmp, dest_path)
        print(f"  ✓ Successfully downloaded {desc}")
        return True
    else:
        print(f"  ⚠️ aria2 failed, trying wget for {desc}...")
        wget_cmd = ["wget", "-q", "-c", "-O", dest_path]
        if headers:
            for h in headers:
                wget_cmd.extend(["--header", h])
        wget_cmd.append(url)
        subprocess.run(wget_cmd)
        if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000000:
            print(f"  ✓ (wget) Downloaded {desc}")
            return True
        else:
            print(f"  ❌ Failed downloading {desc}")
            return False

# --- InstantID & InsightFace ---
download_file(
    "https://huggingface.co/InstantX/InstantID/resolve/main/ip-adapter.bin",
    f"{LOCAL_ROOT}/models/instantid/ip-adapter.bin",
    "InstantID IP-Adapter (~1.4 GB)"
)
download_file(
    "https://huggingface.co/InstantX/InstantID/resolve/main/ControlNetModel/diffusion_pytorch_model.safetensors",
    f"{LOCAL_ROOT}/models/controlnet/instantid_controlnet.safetensors",
    "InstantID ControlNet (~2.5 GB)"
)

antelope_models = {
    "1k3d68.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/1k3d68.onnx",
    "2d106det.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/2d106det.onnx",
    "genderage.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/genderage.onnx",
    "glintr100.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/glintr100.onnx",
    "scrfd_10g_bnkps.onnx": "https://huggingface.co/DIAMONIK7777/antelopev2/resolve/main/scrfd_10g_bnkps.onnx",
}
for fname, url in antelope_models.items():
    download_file(url, f"{LOCAL_ROOT}/models/insightface/models/antelopev2/{fname}", f"antelopev2/{fname}")

# --- IP-Adapter SDXL & CLIP-Vision ---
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

# --- Impact Pack YOLO Face & Segmentation Detectors ---
download_file(
    "https://huggingface.co/Bingsu/adetailer/resolve/main/face_yolov8m.pt",
    f"{LOCAL_ROOT}/models/ultralytics/bbox/face_yolov8m.pt",
    "Face YOLOv8m Detector (~50 MB)"
)
download_file(
    "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth",
    f"{LOCAL_ROOT}/models/sams/sam_vit_b_01ec64.pth",
    "Segment Anything (SAM) ViT-B (~375 MB)"
)

# --- Checkpoints: Lustify SDXL v3.0 (Direct Hugging Face CDN mirror - No Token Required!) ---
download_file(
    "https://huggingface.co/xxxpo13/LUSTIFY_SDXL/resolve/main/lustifySDXLNSFWSFW_v30.safetensors",
    f"{LOCAL_ROOT}/models/checkpoints/lustifySDXLNSFWSFW_v30.safetensors",
    "Lustify SDXL v3.0 Checkpoint (~6.4 GB)"
)

# 6. Launch ComfyUI & Cloudflare Tunnel
print("\n[6/6] Launching Accelerated ComfyUI & Cloudflare Tunnel...")
# Install cloudflared if needed
if not os.path.exists("/usr/local/bin/cloudflared") and not os.path.exists("/usr/bin/cloudflared"):
    subprocess.run(["wget", "-q", "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb", "-O", "/tmp/cloudflared.deb"])
    subprocess.run(["dpkg", "-i", "/tmp/cloudflared.deb"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Kill any lingering instances
subprocess.run(["fuser", "-k", "8188/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["pkill", "-9", "-f", "cloudflared"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)

# Start ComfyUI with PyTorch SDPA cross-attention (no --lowvram to prevent staging delays)
comfy_log = open("/tmp/comfyui.log", "w")
comfy_proc = subprocess.Popen(
    [
        sys.executable,
        f"{LOCAL_ROOT}/main.py",
        "--listen", "0.0.0.0",
        "--port", "8188",
        "--use-pytorch-cross-attention"
    ],
    stdout=comfy_log,
    stderr=subprocess.STDOUT,
    start_new_session=True
)
print("  ComfyUI process started (PID:", comfy_proc.pid, ")")
print("  Waiting 15 seconds for node initialization...")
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
for _ in range(35):
    time.sleep(1)
    if os.path.exists(tunnel_log_path):
        with open(tunnel_log_path, "r") as f:
            content = f.read()
            match = re.search(r"https://[-a-zA-Z0-9_.]+\.trycloudflare\.com", content)
            if match:
                tunnel_url = match.group(0)
                break

if tunnel_url:
    print("\n" + "=" * 70)
    print(f"🎉 COMFYUI LIVE & ACCELERATED: {tunnel_url}")
    print("=" * 70)
    with open("/tmp/tunnel_url.txt", "w") as f:
        f.write(tunnel_url)
else:
    print("⚠️ Tunnel started, check /tmp/tunnel.log for URL")
