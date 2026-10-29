#!/usr/bin/env python3
"""
Remote ComfyUI CLI Client with High-Fidelity Regional IP-Adapter Conditioning.

Usage:
  python3 bin/generate_comfyui_client.py \
    --url "https://xxxx.trycloudflare.com" \
    --prompt "Cinematic Bronze Age Jericho market..." \
    --ref-nora ref/characters/sheet-nora-photorealistic-raw.png \
    --ref-clover ref/characters/sheet-clover-body-face.png \
    --ref-bull ref/characters/sheet-bull-body-face.png \
    --ref-wolf ref/characters/sheet-wolf-face-body.png \
    --ref-bear ref/characters/sheet-bear-face-body.png \
    --output images/ch21-0201-nora-market-regional.png
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.parse

def generate_spatial_masks(mask_dir="/tmp/jericho_masks", width=1344, height=768):
    os.makedirs(mask_dir, exist_ok=True)
    mask_definitions = {
        "bull": f"rectangle 0,0 330,{height}",
        "nora": f"rectangle 300,0 660,{height}",
        "clover": f"rectangle 630,0 990,{height}",
        "wolf": f"rectangle 960,0 {width},{height}",
        "bear": f"rectangle 250,0 1100,450"
    }
    generated_paths = {}
    for key, rect in mask_definitions.items():
        out_path = os.path.join(mask_dir, f"mask_{key}.png")
        cmd = [
            "convert",
            "-size", f"{width}x{height}",
            "xc:black",
            "-fill", "white",
            "-draw", rect,
            "-blur", "0x20",
            out_path
        ]
        subprocess.run(cmd, check=True)
        generated_paths[key] = out_path
    return generated_paths

def upload_image(base_url, image_path):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
    filename = os.path.basename(image_path)
    url = f"{base_url.rstrip('/')}/upload/image"
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    with open(image_path, "rb") as f:
        file_bytes = f.read()

    data = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{filename}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        uploaded_name = result.get("name", filename)
        print(f"Uploaded {filename} -> {uploaded_name}")
        return uploaded_name

def build_regional_workflow(global_prompt, uploaded_refs, uploaded_masks):
    """
    Constructs a true Multi-Character Regional Conditioning workflow.
    """
    workflow = {
        # Core Models
        "1": {
            "inputs": {"ckpt_name": "sd_xl_base_1.0.safetensors"},
            "class_type": "CheckpointLoaderSimple"
        },
        "2": {
            "inputs": {"ipadapter_file": "ip-adapter-plus_sdxl_vit-h.safetensors"},
            "class_type": "IPAdapterModelLoader"
        },
        "3": {
            "inputs": {"clip_name": "CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors"},
            "class_type": "CLIPVisionLoader"
        },
        # Global Prompts
        "4": {
            "inputs": {
                "text": global_prompt,
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        "5": {
            "inputs": {
                "text": "low quality, blurry, deformed, disfigured, distorted, plastic, cartoon, 3d render, doll, mutated hands, extra limbs, bad anatomy, text, watermark",
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        }
    }

    # Character-specific regional prompts
    regional_prompts = {
        "nora": "Nora, beautiful 19-year-old fair-skinned noblewoman, wavy honey-blonde hair with side braids and bronze beads, delicate facial features, opulent bust in a thin cream linen dress with bronze disc belt, standing barefoot, proud and defiant",
        "clover": "Clover, athletic scarred Aegean warrior slave, sharp masculine jawline, short trimmed beard, confident mocking smirk, wearing simple red loincloth, holding an earthenware bowl of water",
        "bull": "The Bull, massive muscular Amorite powerhouse, completely bald shaved head, short black beard, scarred shoulders, setting down a heavy rough sack of barley in stunned awe",
        "wolf": "The Wolf, lean wiry athletic desert predator, sharp chiselled features, short spiky hair, brazen predatory grin, creeping forward on bare feet",
        "bear": "The Bear, colossal mountain giant, wild curly dark hair, full thick black beard, broad chest, towering in the mudbrick archway shadow"
    }

    next_node_id = 10
    regional_param_nodes = []

    for char_key in ["bull", "nora", "clover", "wolf", "bear"]:
        ref_img_name = uploaded_refs.get(char_key)
        mask_img_name = uploaded_masks.get(char_key)

        if not ref_img_name or not mask_img_name:
            continue

        load_ref_id = str(next_node_id)
        load_mask_id = str(next_node_id + 1)
        img_to_mask_id = str(next_node_id + 2)
        local_prompt_id = str(next_node_id + 3)
        reg_cond_id = str(next_node_id + 4)
        next_node_id += 5

        # 1. Load Reference Image
        workflow[load_ref_id] = {
            "inputs": {"image": ref_img_name, "upload": "image"},
            "class_type": "LoadImage"
        }

        # 2. Load Spatial Mask Image
        workflow[load_mask_id] = {
            "inputs": {"image": mask_img_name, "upload": "image"},
            "class_type": "LoadImage"
        }

        # 3. Convert Image to Mask
        workflow[img_to_mask_id] = {
            "inputs": {
                "channel": "red",
                "image": [load_mask_id, 0]
            },
            "class_type": "ImageToMask"
        }

        # 4. Regional Text Prompt
        workflow[local_prompt_id] = {
            "inputs": {
                "text": regional_prompts.get(char_key, ""),
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        }

        # 5. IPAdapter Regional Conditioning Node
        workflow[reg_cond_id] = {
            "inputs": {
                "image_weight": 0.95,
                "prompt_weight": 1.0,
                "weight_type": "linear",
                "start_at": 0.0,
                "end_at": 1.0,
                "image": [load_ref_id, 0],
                "mask": [img_to_mask_id, 0],
                "positive": [local_prompt_id, 0],
                "negative": ["5", 0]
            },
            "class_type": "IPAdapterRegionalConditioning"
        }

        regional_param_nodes.append(reg_cond_id)

    # Combine Regional Params (up to 5)
    combine_id = str(next_node_id)
    combine_inputs = {
        "params_1": [regional_param_nodes[0], 0],
        "params_2": [regional_param_nodes[1], 0]
    }
    if len(regional_param_nodes) >= 3:
        combine_inputs["params_3"] = [regional_param_nodes[2], 0]
    if len(regional_param_nodes) >= 4:
        combine_inputs["params_4"] = [regional_param_nodes[3], 0]
    if len(regional_param_nodes) >= 5:
        combine_inputs["params_5"] = [regional_param_nodes[4], 0]

    workflow[combine_id] = {
        "inputs": combine_inputs,
        "class_type": "IPAdapterCombineParams"
    }

    # Apply Combined Params to Model
    apply_from_params_id = str(next_node_id + 1)
    workflow[apply_from_params_id] = {
        "inputs": {
            "combine_embeds": "concat",
            "embeds_scaling": "V only",
            "model": ["1", 0],
            "ipadapter": ["2", 0],
            "ipadapter_params": [combine_id, 0],
            "clip_vision": ["3", 0]
        },
        "class_type": "IPAdapterFromParams"
    }

    # Empty Latent Image (1344 x 768)
    latent_id = str(next_node_id + 2)
    workflow[latent_id] = {
        "inputs": {
            "width": 1344,
            "height": 768,
            "batch_size": 1
        },
        "class_type": "EmptyLatentImage"
    }

    # KSampler
    sampler_id = str(next_node_id + 3)
    workflow[sampler_id] = {
        "inputs": {
            "seed": int(time.time() * 1000) % 1000000000,
            "steps": 32,
            "cfg": 6.5,
            "sampler_name": "dpmpp_2m",
            "scheduler": "karras",
            "denoise": 1.0,
            "model": [apply_from_params_id, 0],
            "positive": ["4", 0],
            "negative": ["5", 0],
            "latent_image": [latent_id, 0]
        },
        "class_type": "KSampler"
    }

    # VAE Decode
    vae_id = str(next_node_id + 4)
    workflow[vae_id] = {
        "inputs": {
            "samples": [sampler_id, 0],
            "vae": ["1", 2]
        },
        "class_type": "VAEDecode"
    }

    # Save Output Image
    save_id = str(next_node_id + 5)
    workflow[save_id] = {
        "inputs": {
            "filename_prefix": "jericho_ch21_regional",
            "images": [vae_id, 0]
        },
        "class_type": "SaveImage"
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
    print(f"Queued prompt ID: {prompt_id}. Waiting for GPU execution...")
    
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
                            print(f"Success! Saved generated image to: {output_path}")
                            return True
        except Exception:
            pass

        if time.time() - start_time > 400:
            raise TimeoutError("Generation timed out after 6 minutes.")
        time.sleep(3)

def main():
    parser = argparse.ArgumentParser(description="Generate high-fidelity illustrations via remote ComfyUI + Regional IP-Adapter")
    parser.add_argument("--url", required=True, help="Public URL of the remote ComfyUI instance")
    parser.add_argument("--prompt", required=True, help="Full descriptive prompt")
    parser.add_argument("--output", default="output.png", help="Local output file path")
    parser.add_argument("--ref-nora", help="Path to Nora reference image")
    parser.add_argument("--ref-clover", help="Path to Clover reference image")
    parser.add_argument("--ref-bull", help="Path to Bull reference image")
    parser.add_argument("--ref-wolf", help="Path to Wolf reference image")
    parser.add_argument("--ref-bear", help="Path to Bear reference image")

    args = parser.parse_args()
    base_url = args.url.strip()

    # Step 1: Generate spatial feathered masks
    print("[1/4] Generating spatial masks...")
    masks = generate_spatial_masks()

    # Step 2: Upload references and masks
    print("[2/4] Uploading reference sheets and masks to remote GPU...")
    uploaded_refs = {}
    uploaded_masks = {}

    for key, path in [
        ("bull", args.ref_bull),
        ("nora", args.ref_nora),
        ("clover", args.ref_clover),
        ("wolf", args.ref_wolf),
        ("bear", args.ref_bear)
    ]:
        if path and os.path.exists(path):
            uploaded_refs[key] = upload_image(base_url, path)
        if key in masks and os.path.exists(masks[key]):
            uploaded_masks[key] = upload_image(base_url, masks[key])

    # Step 3: Build and queue workflow
    print("[3/4] Assembling Regional Conditioning graph...")
    workflow = build_regional_workflow(args.prompt, uploaded_refs, uploaded_masks)
    prompt_id = queue_prompt(base_url, workflow)

    # Step 4: Poll and download output
    print("[4/4] Executing on GPU...")
    poll_and_download(base_url, prompt_id, args.output)

if __name__ == "__main__":
    main()
