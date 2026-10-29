#!/usr/bin/env python3
"""
Remote FLUX.1-dev CLI Client for ComfyUI.
Leverages the 12-billion parameter Flow Transformer (MMDiT) with T5-XXL text understanding.

Usage:
  python3 bin/generate_flux_client.py \
    --url "https://xxxx.trycloudflare.com" \
    --prompt "Cinematic 8k photograph of an ancient Bronze Age Canaanite market alley in Jericho, scene from Chapter 21..." \
    --output images/ch21-flux-scene.png \
    --width 1344 \
    --height 768 \
    --steps 24 \
    --guidance 3.5
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.parse

def build_flux_workflow(prompt_text, width=1344, height=768, steps=24, guidance=3.5, seed=None):
    if seed is None:
        seed = int(time.time() * 1000) % 1000000000

    workflow = {
        # 1. FLUX.1-dev UNet (GGUF)
        "1": {
            "inputs": {
                "unet_name": "flux1-dev-Q4_0.gguf"
            },
            "class_type": "UnetLoaderGGUF"
        },
        # 2. Dual CLIP Loader (T5-XXL + CLIP-L)
        "2": {
            "inputs": {
                "clip_name1": "t5xxl_fp8_e4m3fn_scaled.safetensors",
                "clip_name2": "clip_l.safetensors",
                "type": "flux"
            },
            "class_type": "DualCLIPLoader"
        },
        # 3. FLUX VAE
        "3": {
            "inputs": {
                "vae_name": "ae.safetensors"
            },
            "class_type": "VAELoader"
        },
        # 4. Prompt Conditioning (T5-XXL processes full complex sentence relationships)
        "4": {
            "inputs": {
                "text": prompt_text,
                "clip": ["2", 0]
            },
            "class_type": "CLIPTextEncode"
        },
        # 5. Flux Guidance Node (Guidance 3.5 is the sweet spot for Dev)
        "5": {
            "inputs": {
                "guidance": guidance,
                "conditioning": ["4", 0]
            },
            "class_type": "FluxGuidance"
        },
        # 6. Canvas Latents
        "6": {
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1
            },
            "class_type": "EmptyLatentImage"
        },
        # 7. KSampler (Euler + Simple / Beta for FLUX)
        "7": {
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": 1.0,
                "sampler_name": "euler",
                "scheduler": "simple",
                "denoise": 1.0,
                "model": ["1", 0],
                "positive": ["5", 0],
                "negative": ["4", 0],
                "latent_image": ["6", 0]
            },
            "class_type": "KSampler"
        },
        # 8. VAE Decode
        "8": {
            "inputs": {
                "samples": ["7", 0],
                "vae": ["3", 0]
            },
            "class_type": "VAEDecode"
        },
        # 9. Save Image
        "9": {
            "inputs": {
                "filename_prefix": "jericho_flux",
                "images": ["8", 0]
            },
            "class_type": "SaveImage"
        }
    }
    return workflow

def queue_prompt(base_url, workflow):
    url = f"{base_url.rstrip('/')}/prompt"
    payload = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res.get("prompt_id")

def poll_and_download(base_url, prompt_id, output_path):
    history_url = f"{base_url.rstrip('/')}/history/{prompt_id}"
    print(f"Queued prompt ID: {prompt_id}. Waiting for FLUX GPU execution...")
    start_time = time.time()
    while True:
        try:
            with urllib.request.urlopen(history_url) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if prompt_id in data:
                    outputs = data[prompt_id].get("outputs", {})
                    for node_id, node_out in outputs.items():
                        if "images" in node_out and len(node_out["images"]) > 0:
                            img_info = node_out["images"][0]
                            filename = img_info["filename"]
                            subfolder = img_info.get("subfolder", "")
                            img_type = img_info.get("type", "output")
                            
                            view_url = (
                                f"{base_url.rstrip('/')}/view?"
                                f"filename={urllib.parse.quote(filename)}&"
                                f"subfolder={urllib.parse.quote(subfolder)}&"
                                f"type={urllib.parse.quote(img_type)}"
                            )
                            print(f"Downloading output from: {view_url}")
                            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
                            urllib.request.urlretrieve(view_url, output_path)
                            print(f"Success! FLUX image saved to: {output_path}")
                            return True
        except Exception:
            pass

        if time.time() - start_time > 450:
            raise TimeoutError("FLUX generation timed out after 7.5 minutes.")
        time.sleep(3)

def main():
    parser = argparse.ArgumentParser(description="Remote FLUX.1-dev CLI Client")
    parser.add_argument("--url", required=True, help="Public URL of the remote ComfyUI instance")
    parser.add_argument("--prompt", required=True, help="Full detailed prompt for FLUX")
    parser.add_argument("--output", default="output.png", help="Output file path")
    parser.add_argument("--width", type=int, default=1344, help="Width (default: 1344)")
    parser.add_argument("--height", type=int, default=768, help="Height (default: 768)")
    parser.add_argument("--steps", type=int, default=24, help="Steps (default: 24)")
    parser.add_argument("--guidance", type=float, default=3.5, help="Flux Guidance (default: 3.5)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")

    args = parser.parse_args()
    base_url = args.url.strip()

    print("\nAssembling FLUX.1-dev workflow...")
    workflow = build_flux_workflow(
        args.prompt,
        width=args.width,
        height=args.height,
        steps=args.steps,
        guidance=args.guidance,
        seed=args.seed
    )

    prompt_id = queue_prompt(base_url, workflow)
    poll_and_download(base_url, prompt_id, args.output)

if __name__ == "__main__":
    main()
