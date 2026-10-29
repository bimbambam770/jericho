#!/usr/bin/env python3
"""
RealisticVision V6.0 + IP-Adapter Full Face CLI Client.
Generates Nora with exact facial likeness and her canonical voluptuous hourglass figure.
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
            print(f"Uploaded reference portrait {image_path} -> {remote_name}")
            return remote_name
        else:
            raise RuntimeError(f"Failed to upload image: {res.status_code} {res.text}")

def build_sd15_ipadapter_workflow(prompt_text, ref_image_name="nora_ref.png", width=512, height=768, steps=28, cfg=6.5, weight=0.68, end_at=0.85, seed=None):
    if seed is None:
        seed = int(time.time() * 1000) % 1000000000

    workflow = {
        # 1. Base Checkpoint (Realistic Vision V6.0 B1)
        "1": {
            "inputs": {
                "ckpt_name": "realisticVision_v60B1.safetensors"
            },
            "class_type": "CheckpointLoaderSimple"
        },
        # 2. VAE Loader
        "2": {
            "inputs": {
                "vae_name": "vae-ft-mse-840000-ema-pruned.safetensors"
            },
            "class_type": "VAELoader"
        },
        # 3. CLIP-Vision Loader
        "3": {
            "inputs": {
                "clip_name": "CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors"
            },
            "class_type": "CLIPVisionLoader"
        },
        # 4. IP-Adapter Full Face Model Loader
        "4": {
            "inputs": {
                "ipadapter_file": "ip-adapter-plus-face_sd15.safetensors"
            },
            "class_type": "IPAdapterModelLoader"
        },
        # 5. Load Reference Portrait
        "5": {
            "inputs": {
                "image": ref_image_name,
                "upload": "image"
            },
            "class_type": "LoadImage"
        },
        # 6. Apply IP-Adapter Full Face
        "6": {
            "inputs": {
                "weight": weight,
                "weight_type": "linear",
                "combine_embeds": "concat",
                "start_at": 0.0,
                "end_at": end_at,
                "embeds_scaling": "V only",
                "model": ["1", 0],
                "ipadapter": ["4", 0],
                "image": ["5", 0],
                "clip_vision": ["3", 0]
            },
            "class_type": "IPAdapterAdvanced"
        },
        # 7. Positive Prompt
        "7": {
            "inputs": {
                "text": prompt_text,
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        # 8. Negative Prompt
        "8": {
            "inputs": {
                "text": "flat chest, small bust, thin, skinny, athletic flat, modern clothing, clean white wall, plastic skin, 3d, cartoon, anime, blurry, low quality, bad anatomy, deformed, distorted face, extra limbs",
                "clip": ["1", 1]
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
        # 10. KSampler (DPM++ 2M Karras)
        "10": {
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 1.0,
                "model": ["6", 0],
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
                "vae": ["2", 0]
            },
            "class_type": "VAEDecode"
        },
        # 12. Save Image
        "12": {
            "inputs": {
                "filename_prefix": "jericho_nora_rv6",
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

def wait_for_execution(base_url, prompt_id, timeout=300):
    start = time.time()
    history_url = f"{base_url.rstrip('/')}/history/{prompt_id}"
    last_err = None
    
    while time.time() - start < timeout:
        time.sleep(2)
        try:
            req = urllib.request.Request(history_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if prompt_id in data:
                    status = data[prompt_id].get("status", {})
                    if status.get("status_str") == "error":
                        messages = status.get("messages", [])
                        raise RuntimeError(f"ComfyUI execution failed: {messages}")
                    outputs = data[prompt_id].get("outputs", {})
                    for node_id, node_out in outputs.items():
                        if "images" in node_out and len(node_out["images"]) > 0:
                            img_info = node_out["images"][0]
                            return img_info["filename"], img_info.get("subfolder", ""), img_info.get("type", "output")
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}: {e.reason}"
        except Exception as e:
            last_err = str(e)
    raise TimeoutError(f"Job {prompt_id} timed out after {timeout}s (Last error: {last_err})")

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
    parser = argparse.ArgumentParser(description="RealisticVision V6.0 + IP-Adapter Face Client")
    parser.add_argument("--url", default="https://within-drain-mind-blind.trycloudflare.com", help="Cloudflare tunnel URL")
    parser.add_argument("--prompt", required=True, help="Image prompt")
    parser.add_argument("--ref-image", default="ref/portraits_clean/portrait_nora_face_crop.png", help="Reference portrait image")
    parser.add_argument("--output", default="images/nora-rv6-voluptuous.png", help="Output path")
    parser.add_argument("--width", type=int, default=512)
    parser.add_argument("--height", type=int, default=768)
    parser.add_argument("--steps", type=int, default=28)
    parser.add_argument("--cfg", type=float, default=6.5)
    parser.add_argument("--weight", type=float, default=0.68)
    parser.add_argument("--end-at", type=float, default=0.85)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    ref_name = "nora_ref.png"
    if os.path.exists(args.ref_image):
        ref_name = upload_ref_image(args.url, args.ref_image, "nora_ref.png")

    print("\nAssembling RealisticVision V6.0 + IP-Adapter Face workflow...")
    workflow = build_sd15_ipadapter_workflow(
        prompt_text=args.prompt,
        ref_image_name=ref_name,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        weight=args.weight,
        end_at=args.end_at,
        seed=args.seed
    )

    t0 = time.time()
    prompt_id = queue_prompt(args.url, workflow)
    print(f"Queued prompt ID: {prompt_id}. Waiting for GPU execution (~15s)...")

    fname, subf, itype = wait_for_execution(args.url, prompt_id)
    download_image(args.url, fname, subf, itype, args.output)
    t_total = time.time() - t0
    print(f"Success! Image generated in {t_total:.1f}s and saved to: {args.output}")

if __name__ == "__main__":
    main()
