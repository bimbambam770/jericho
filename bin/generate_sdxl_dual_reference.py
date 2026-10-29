#!/usr/bin/env python3
"""
Dual Reference SDXL Client (Face + Body) for Lustify SDXL
Applies a chained Dual IP-Adapter pipeline:
  1. Body reference (weight ~0.45) -> sets the voluptuous hourglass proportions & posture
  2. Face reference (weight ~0.75) -> sets the facial identity & hair
"""

import argparse
import json
import os
import time
import urllib.request
import requests

DEFAULT_URL = "https://persons-adjacent-desert-determining.trycloudflare.com"

def upload_ref_image(base_url, image_path, remote_name):
    url = f"{base_url.rstrip('/')}/upload/image"
    with open(image_path, 'rb') as f:
        files = {'image': (remote_name, f, 'image/png')}
        data = {'overwrite': 'true'}
        res = requests.post(url, files=files, data=data)
        if res.status_code == 200:
            print(f"Uploaded reference {image_path} -> {remote_name}")
            return remote_name
        else:
            raise RuntimeError(f"Failed to upload {image_path}: {res.status_code} {res.text}")

def build_dual_reference_workflow(
    prompt_text,
    face_ref_name="nora_face.png",
    body_ref_name="nora_body.png",
    width=832,
    height=1152,
    steps=28,
    cfg=4.0,
    face_weight=0.75,
    body_weight=0.45,
    seed=None
):
    if seed is None:
        seed = int(time.time() * 1000) % 1000000000

    workflow = {
        # 1. SDXL Base Checkpoint (Lustify SDXL v3.0)
        "1": {
            "inputs": {
                "ckpt_name": "lustifySDXLNSFWSFW_v30.safetensors"
            },
            "class_type": "CheckpointLoaderSimple"
        },
        # 2. SDXL VAE
        "2": {
            "inputs": {
                "vae_name": "sdxl.vae.safetensors"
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
        # 4. IP-Adapter Plus Face Model Loader
        "4": {
            "inputs": {
                "ipadapter_file": "ip-adapter-plus-face_sdxl_vit-h.safetensors"
            },
            "class_type": "IPAdapterModelLoader"
        },
        # 5. Load Body Reference Image
        "5": {
            "inputs": {
                "image": body_ref_name,
                "upload": "image"
            },
            "class_type": "LoadImage"
        },
        # 6. Apply Body Reference (First Stage)
        "6": {
            "inputs": {
                "weight": body_weight,
                "weight_type": "linear",
                "combine_embeds": "concat",
                "start_at": 0.0,
                "end_at": 0.70,
                "embeds_scaling": "V only",
                "model": ["1", 0],
                "ipadapter": ["4", 0],
                "image": ["5", 0],
                "clip_vision": ["3", 0]
            },
            "class_type": "IPAdapterAdvanced"
        },
        # 7. Load Face Reference Image
        "7": {
            "inputs": {
                "image": face_ref_name,
                "upload": "image"
            },
            "class_type": "LoadImage"
        },
        # 8. Apply Face Reference (Second Stage on top of Body)
        "8": {
            "inputs": {
                "weight": face_weight,
                "weight_type": "linear",
                "combine_embeds": "concat",
                "start_at": 0.0,
                "end_at": 0.90,
                "embeds_scaling": "V only",
                "model": ["6", 0],
                "ipadapter": ["4", 0],
                "image": ["7", 0],
                "clip_vision": ["3", 0]
            },
            "class_type": "IPAdapterAdvanced"
        },
        # 9. Positive Prompt
        "9": {
            "inputs": {
                "text": prompt_text,
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        # 10. Negative Prompt
        "10": {
            "inputs": {
                "text": "small breasts, flat chest, modest bust, slender, athletic, skinny, boyish, medium breasts, normal bust, studio lighting, plastic skin, oversaturated, digital render, 3d, cartoon, anime, blurry, low quality, bad anatomy, deformed, distorted face, extra limbs",
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        # 11. Empty Latent
        "11": {
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1
            },
            "class_type": "EmptyLatentImage"
        },
        # 12. KSampler (DPM++ 2M Karras)
        "12": {
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 1.0,
                "model": ["8", 0],
                "positive": ["9", 0],
                "negative": ["10", 0],
                "latent_image": ["11", 0]
            },
            "class_type": "KSampler"
        },
        # 13. VAE Decode (Using Checkpoint built-in FP32 VAE)
        "13": {
            "inputs": {
                "samples": ["12", 0],
                "vae": ["1", 2]
            },
            "class_type": "VAEDecode"
        },
        # 14. Save Image
        "14": {
            "inputs": {
                "filename_prefix": "nora_dual_ref",
                "images": ["13", 0]
            },
            "class_type": "SaveImage"
        }
    }
    return workflow

def queue_prompt(base_url, workflow):
    url = f"{base_url.rstrip('/')}/prompt"
    payload = {"prompt": workflow}
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers)
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode('utf-8'))
        return res['prompt_id']

def wait_for_execution(base_url, prompt_id, poll_interval=1.5, max_wait=240):
    history_url = f"{base_url.rstrip('/')}/history/{prompt_id}"
    t_start = time.time()
    while time.time() - t_start < max_wait:
        try:
            with urllib.request.urlopen(history_url) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                if prompt_id in data:
                    outputs = data[prompt_id].get('outputs', {})
                    if '14' in outputs:
                        images = outputs['14']['images']
                        if images:
                            img_info = images[0]
                            return img_info['filename'], img_info.get('subfolder', ''), img_info.get('type', 'output')
        except Exception:
            pass
        time.sleep(poll_interval)
    raise TimeoutError("Timed out waiting for ComfyUI execution")

def download_image(base_url, filename, subfolder, img_type, output_path):
    url = f"{base_url.rstrip('/')}/view?filename={filename}&subfolder={subfolder}&type={img_type}"
    print(f"Downloading output from: {url}")
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    urllib.request.urlretrieve(url, output_path)

def main():
    parser = argparse.ArgumentParser(description="Dual Reference SDXL Client (Face + Body)")
    parser.add_argument("--url", default=DEFAULT_URL, help="Cloudflare tunnel URL")
    parser.add_argument("--prompt", required=True, help="Image instruction prompt")
    parser.add_argument("--face-ref", default="ref/portraits_clean/portrait_nora_face_crop.png", help="Face reference image")
    parser.add_argument("--body-ref", default="ref/portraits_clean/nora_body_sheet_crop.png", help="Body reference image")
    parser.add_argument("--output", default="images/nora-dual-ref.png", help="Output path")
    parser.add_argument("--width", type=int, default=832)
    parser.add_argument("--height", type=int, default=1152)
    parser.add_argument("--steps", type=int, default=28)
    parser.add_argument("--cfg", type=float, default=4.0)
    parser.add_argument("--face-weight", type=float, default=0.75)
    parser.add_argument("--body-weight", type=float, default=0.45)
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    face_remote = upload_ref_image(args.url, args.face_ref, "nora_face_ref.png")
    body_remote = upload_ref_image(args.url, args.body_ref, "nora_body_ref.png")

    print("\nAssembling Dual Reference (Face + Body) Lustify SDXL workflow...")
    workflow = build_dual_reference_workflow(
        prompt_text=args.prompt,
        face_ref_name=face_remote,
        body_ref_name=body_remote,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        face_weight=args.face_weight,
        body_weight=args.body_weight,
        seed=args.seed
    )

    t0 = time.time()
    prompt_id = queue_prompt(args.url, workflow)
    print(f"Queued prompt ID: {prompt_id}. Waiting for SDXL Dual-Reference execution (~25s)...")

    fname, subf, itype = wait_for_execution(args.url, prompt_id)
    download_image(args.url, fname, subf, itype, args.output)
    t_total = time.time() - t0
    print(f"Success! Image generated in {t_total:.1f}s and saved to: {args.output}")

if __name__ == "__main__":
    main()
