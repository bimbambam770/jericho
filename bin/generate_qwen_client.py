#!/usr/bin/env python3
"""
Remote Qwen-Image-Edit-2511 CLI Client with 4-Step Lightning Acceleration.
Preserves character facial geometry from reference images while rendering in ~4 steps.
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.parse
import requests

def upload_ref_image(base_url, image_path, remote_name):
    url = f"{base_url.rstrip('/')}/upload/image"
    with open(image_path, 'rb') as f:
        files = {'image': (remote_name, f, 'image/png')}
        data = {'overwrite': 'true'}
        res = requests.post(url, files=files, data=data)
        if res.status_code == 200:
            print(f"Uploaded reference image {image_path} -> {remote_name}")
            return remote_name
        else:
            raise RuntimeError(f"Failed to upload image: {res.status_code} {res.text}")

def build_qwen_lightning_workflow(prompt_text, ref_image_name="nora_ref.png", width=768, height=1024, steps=4, cfg=1.0, shift=3.0, seed=None):
    if seed is None:
        seed = int(time.time() * 1000) % 1000000000

    workflow = {
        # 1. Unet Loader GGUF
        "1": {
            "inputs": {
                "unet_name": "qwen-image-edit-2511-Q4_K_M.gguf"
            },
            "class_type": "UnetLoaderGGUF"
        },
        # 2. CLIP Loader GGUF (Qwen2.5-VL)
        "2": {
            "inputs": {
                "clip_name": "Qwen2.5-VL-7B-Instruct-UD-Q4_K_XL.gguf",
                "type": "qwen_image"
            },
            "class_type": "CLIPLoaderGGUF"
        },
        # 3. 4-Step Lightning LoRA
        "3": {
            "inputs": {
                "lora_name": "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors",
                "strength_model": 1.0,
                "strength_clip": 1.0,
                "model": ["1", 0],
                "clip": ["2", 0]
            },
            "class_type": "LoraLoader"
        },
        # 4. Model Sampling AuraFlow
        "4": {
            "inputs": {
                "shift": shift,
                "sampling": "flow",
                "model": ["3", 0]
            },
            "class_type": "ModelSamplingAuraFlow"
        },
        # 5. VAE Loader
        "5": {
            "inputs": {
                "vae_name": "qwen_image_vae.safetensors"
            },
            "class_type": "VAELoader"
        },
        # 6. Load Reference Image
        "6": {
            "inputs": {
                "image": ref_image_name,
                "upload": "image"
            },
            "class_type": "LoadImage"
        },
        # 7. Text Encode Qwen Image Edit (Multimodal with reference)
        "7": {
            "inputs": {
                "prompt": prompt_text,
                "clip": ["3", 1],
                "vae": ["5", 0],
                "image": ["6", 0]
            },
            "class_type": "TextEncodeQwenImageEdit"
        },
        # 8. Negative Conditioning
        "8": {
            "inputs": {
                "text": "blurry, bad anatomy, deformed, distorted face, oversaturated, low quality",
                "clip": ["3", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        # 9. Empty Latent
        "9": {
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1
            },
            "class_type": "EmptyLatentImage"
        },
        # 10. KSampler (Lightning 4-step)
        "10": {
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": "euler",
                "scheduler": "simple",
                "denoise": 1.0,
                "model": ["4", 0],
                "positive": ["7", 0],
                "negative": ["8", 0],
                "latent_image": ["9", 0]
            },
            "class_type": "KSampler"
        },
        # 11. VAE Decode
        "11": {
            "inputs": {
                "samples": ["10", 0],
                "vae": ["5", 0]
            },
            "class_type": "VAEDecode"
        },
        # 12. Save Image
        "12": {
            "inputs": {
                "filename_prefix": "jericho_qwen_lightning",
                "images": ["11", 0]
            },
            "class_type": "SaveImage"
        }
    }
    return workflow

def queue_prompt(base_url, workflow):
    url = f"{base_url.rstrip('/')}/prompt"
    payload = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        if "error" in res:
            raise RuntimeError(f"ComfyUI prompt validation error: {res['error']}")
        return res["prompt_id"]

def wait_for_execution(base_url, prompt_id, timeout=600):
    start = time.time()
    history_url = f"{base_url.rstrip('/')}/history/{prompt_id}"
    
    while time.time() - start < timeout:
        time.sleep(3)
        try:
            with urllib.request.urlopen(history_url) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if prompt_id in data:
                    outputs = data[prompt_id].get("outputs", {})
                    for node_id, node_out in outputs.items():
                        if "images" in node_out and len(node_out["images"]) > 0:
                            img_info = node_out["images"][0]
                            return img_info["filename"], img_info.get("subfolder", ""), img_info.get("type", "output")
        except Exception:
            pass
    raise TimeoutError(f"Job {prompt_id} timed out after {timeout}s")

def download_image(base_url, filename, subfolder, img_type, output_path):
    params = urllib.parse.urlencode({
        "filename": filename,
        "subfolder": subfolder,
        "type": img_type
    })
    url = f"{base_url.rstrip('/')}/view?{params}"
    print(f"Downloading output from: {url}")
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    urllib.request.urlretrieve(url, output_path)

def main():
    parser = argparse.ArgumentParser(description="Qwen-Image-Edit-2511 Lightning 4-Step Client")
    parser.add_argument("--url", required=True, help="Cloudflare tunnel URL")
    parser.add_argument("--prompt", required=True, help="Image instruction prompt")
    parser.add_argument("--ref-image", default="ref/portraits_clean/portrait_nora.png", help="Reference image path")
    parser.add_argument("--output", default="images/nora-qwen-lightning.png", help="Output path")
    parser.add_argument("--width", type=int, default=768)
    parser.add_argument("--height", type=int, default=1024)
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--cfg", type=float, default=1.0)
    parser.add_argument("--shift", type=float, default=3.0)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    ref_name = "nora_ref.png"
    if os.path.exists(args.ref_image):
        ref_name = upload_ref_image(args.url, args.ref_image, "nora_ref.png")

    print(f"\nAssembling Qwen-Image-Edit Lightning workflow ({args.steps} steps)...")
    workflow = build_qwen_lightning_workflow(
        prompt_text=args.prompt,
        ref_image_name=ref_name,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        shift=args.shift,
        seed=args.seed
    )

    t0 = time.time()
    prompt_id = queue_prompt(args.url, workflow)
    print(f"Queued prompt ID: {prompt_id}. Waiting for 4-step Lightning execution...")

    fname, subf, itype = wait_for_execution(args.url, prompt_id)
    download_image(args.url, fname, subf, itype, args.output)
    t_total = time.time() - t0
    print(f"Success! Image generated in {t_total:.1f}s and saved to: {args.output}")

if __name__ == "__main__":
    main()
