#!/usr/bin/env python3
"""
Universal Multi-Character Regional Scene Generator for ComfyUI.
Works for ANY scene, ANY chapter, and ANY 1-5 characters dynamically.

Examples:

1. Solo Character Scene:
   python3 bin/generate_scene.py \
     --url "https://xxxx.trycloudflare.com" \
     --scene "Cinematic sunset over the stone ramparts of ancient Jericho..." \
     --char name=rahav,ref=ref/characters/rahabatu/sheet-rahav-body-face.png,pos=center,desc="Rahav in embroidered cream linen robes with gold jewelry, looking across the Jordan valley" \
     --output images/ch01-rahav-ramparts.png

2. Two-Character Intimate Scene:
   python3 bin/generate_scene.py \
     --url "https://xxxx.trycloudflare.com" \
     --scene "Subterranean vaulted stone cellar lit by flickering oil lamps..." \
     --char name=mirbatu,ref=ref/characters/mirbatu/sheet-mirbatu-body-face.png,pos=left,desc="Mirbatu with auburn hair and gold nose hoop, sliding a heavy wooden door bolt" \
     --char name=husband,ref=ref/characters/husband.png,pos=right,desc="Her older merchant husband in embroidered tunic looking shocked" \
     --output images/ch09-mirbatu-vault.png

3. Full Multi-Character Ensemble Scene (e.g. Chapter 21):
   python3 bin/generate_scene.py \
     --url "https://xxxx.trycloudflare.com" \
     --scene "Dusty Canaanite market alley in ancient Jericho with mudbrick walls, hanging dried onions, and clay amphorae" \
     --char name=bull,ref=ref/characters/sheet-bull-body-face.png,pos=left,desc="The Bull, massive bald Amorite lowering a barley sack in awe" \
     --char name=nora,ref=ref/characters/sheet-nora-photorealistic-raw.png,pos=center-left,desc="Nora, fair-skinned noblewoman with honey-blonde hair in cream linen dress" \
     --char name=clover,ref=ref/characters/sheet-clover-body-face.png,pos=center-right,desc="Clover, athletic scarred warrior slave offering a bowl of water with a smirk" \
     --char name=wolf,ref=ref/characters/sheet-wolf-face-body.png,pos=right,desc="The Wolf, lean athletic predator with brazen grin stepping forward" \
     --char name=bear,ref=ref/characters/sheet-bear-face-body.png,pos=background,desc="The Bear, towering bearded mountain giant looming in archway shadow" \
     --output images/ch21-market-ensemble.png
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.parse

POSITION_PRESETS = {
    "full": (0, 100, 0, 100),
    "left": (0, 35, 0, 100),
    "center-left": (20, 50, 0, 100),
    "center": (30, 70, 0, 100),
    "center-right": (50, 80, 0, 100),
    "right": (65, 100, 0, 100),
    "background": (20, 80, 0, 50),
    "foreground-left": (0, 45, 30, 100),
    "foreground-right": (55, 100, 30, 100)
}

def parse_char_arg(char_str):
    """
    Parses key=value pairs from a --char argument:
    name=nora,ref=path.png,pos=center,desc="some prompt",weight=0.9
    """
    params = {}
    tokens = []
    current = []
    in_quotes = False
    
    for char in char_str:
        if char == '"' or char == "'":
            in_quotes = not in_quotes
        elif char == ',' and not in_quotes:
            tokens.append(''.join(current).strip())
            current = []
            continue
        current.append(char)
    if current:
        tokens.append(''.join(current).strip())

    for token in tokens:
        if '=' in token:
            k, v = token.split('=', 1)
            params[k.strip().lower()] = v.strip().strip('"\'')

    if 'name' not in params:
        params['name'] = f"char_{int(time.time()*1000)%1000}"
    if 'ref' not in params:
        raise ValueError(f"Character '{params['name']}' is missing required 'ref=' path.")
    if 'desc' not in params:
        params['desc'] = params['name']
    if 'weight' not in params:
        params['weight'] = 0.65
    else:
        params['weight'] = float(params['weight'])

    return params

def calculate_auto_positions(characters, width, height):
    """
    If no explicit position is given, automatically partition canvas evenly.
    """
    n = len(characters)
    for i, char in enumerate(characters):
        if 'pos' not in char or not char['pos']:
            if n == 1:
                char['pos_box'] = (0, width, 0, height)
            else:
                chunk = width / n
                overlap = chunk * 0.15
                x1 = max(0, int(i * chunk - (overlap if i > 0 else 0)))
                x2 = min(width, int((i + 1) * chunk + (overlap if i < n - 1 else 0)))
                char['pos_box'] = (x1, x2, 0, height)
        else:
            pos_key = char['pos'].lower()
            if pos_key in POSITION_PRESETS:
                x1_pct, x2_pct, y1_pct, y2_pct = POSITION_PRESETS[pos_key]
                char['pos_box'] = (
                    int(width * x1_pct / 100),
                    int(width * x2_pct / 100),
                    int(height * y1_pct / 100),
                    int(height * y2_pct / 100)
                )
            elif '-' in pos_key:
                # Custom x range: "0-30"
                parts = pos_key.split('-')
                x1 = int(width * float(parts[0]) / 100)
                x2 = int(width * float(parts[1]) / 100)
                char['pos_box'] = (x1, x2, 0, height)
            else:
                char['pos_box'] = (0, width, 0, height)

def create_mask_file(pos_box, width, height, output_path):
    x1, x2, y1, y2 = pos_box
    cmd = [
        "convert",
        "-size", f"{width}x{height}",
        "xc:black",
        "-fill", "white",
        "-draw", f"rectangle {x1},{y1} {x2},{y2}",
        "-blur", "0x20",
        output_path
    ]
    subprocess.run(cmd, check=True)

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
        return result.get("name", filename)

def build_universal_workflow(scene_prompt, characters, uploaded_refs, uploaded_masks, width=1344, height=768, steps=32, cfg=6.5, seed=None):
    if seed is None:
        seed = int(time.time() * 1000) % 1000000000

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
        # Global Scene Conditioning
        "4": {
            "inputs": {
                "text": scene_prompt,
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

    next_node_id = 10
    regional_param_nodes = []

    for char in characters:
        char_name = char['name']
        ref_filename = uploaded_refs[char_name]
        mask_filename = uploaded_masks[char_name]

        load_ref_id = str(next_node_id)
        load_mask_id = str(next_node_id + 1)
        img_to_mask_id = str(next_node_id + 2)
        local_prompt_id = str(next_node_id + 3)
        reg_cond_id = str(next_node_id + 4)
        next_node_id += 5

        # Reference Image
        workflow[load_ref_id] = {
            "inputs": {"image": ref_filename, "upload": "image"},
            "class_type": "LoadImage"
        }

        # Spatial Mask
        workflow[load_mask_id] = {
            "inputs": {"image": mask_filename, "upload": "image"},
            "class_type": "LoadImage"
        }

        # Convert Image to Mask
        workflow[img_to_mask_id] = {
            "inputs": {
                "channel": "red",
                "image": [load_mask_id, 0]
            },
            "class_type": "ImageToMask"
        }

        # Local Character Text Prompt
        workflow[local_prompt_id] = {
            "inputs": {
                "text": char['desc'],
                "clip": ["1", 1]
            },
            "class_type": "CLIPTextEncode"
        }

        # Regional Conditioning
        workflow[reg_cond_id] = {
            "inputs": {
                "image_weight": char['weight'],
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

    # Combine Regional Params
    if len(regional_param_nodes) == 1:
        # Single character - pass directly
        ipadapter_params_source = [regional_param_nodes[0], 0]
    else:
        combine_id = str(next_node_id)
        next_node_id += 1
        combine_inputs = {
            "params_1": [regional_param_nodes[0], 0],
            "params_2": [regional_param_nodes[1], 0]
        }
        for idx in range(2, min(len(regional_param_nodes), 5)):
            combine_inputs[f"params_{idx+1}"] = [regional_param_nodes[idx], 0]

        workflow[combine_id] = {
            "inputs": combine_inputs,
            "class_type": "IPAdapterCombineParams"
        }
        ipadapter_params_source = [combine_id, 0]

    # Apply Combined Regional Params to Model
    apply_from_params_id = str(next_node_id)
    workflow[apply_from_params_id] = {
        "inputs": {
            "combine_embeds": "concat",
            "embeds_scaling": "V only",
            "model": ["1", 0],
            "ipadapter": ["2", 0],
            "ipadapter_params": ipadapter_params_source,
            "clip_vision": ["3", 0]
        },
        "class_type": "IPAdapterFromParams"
    }

    # Empty Latent Image
    latent_id = str(next_node_id + 1)
    workflow[latent_id] = {
        "inputs": {
            "width": width,
            "height": height,
            "batch_size": 1
        },
        "class_type": "EmptyLatentImage"
    }

    # KSampler
    sampler_id = str(next_node_id + 2)
    workflow[sampler_id] = {
        "inputs": {
            "seed": seed,
            "steps": steps,
            "cfg": cfg,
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
    vae_id = str(next_node_id + 3)
    workflow[vae_id] = {
        "inputs": {
            "samples": [sampler_id, 0],
            "vae": ["1", 2]
        },
        "class_type": "VAEDecode"
    }

    # Save Output Image
    save_id = str(next_node_id + 4)
    workflow[save_id] = {
        "inputs": {
            "filename_prefix": "jericho_scene",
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
                            print(f"Success! Image saved to: {output_path}")
                            return True
        except Exception:
            pass

        if time.time() - start_time > 400:
            raise TimeoutError("Generation timed out after 6 minutes.")
        time.sleep(3)

def main():
    parser = argparse.ArgumentParser(description="Universal Multi-Character Regional Scene Generator for ComfyUI")
    parser.add_argument("--url", required=True, help="Public URL of the remote ComfyUI instance")
    parser.add_argument("--scene", required=True, help="Overall atmospheric scene and setting prompt")
    parser.add_argument("--char", action="append", default=[], help="Repeatable character descriptor: name=X,ref=path.png,pos=left|center|right,desc=\"prompt\",weight=0.95")
    parser.add_argument("--recipe", help="Optional JSON file defining scene and characters")
    parser.add_argument("--width", type=int, default=1344, help="Canvas width (default: 1344)")
    parser.add_argument("--height", type=int, default=768, help="Canvas height (default: 768)")
    parser.add_argument("--steps", type=int, default=32, help="Sampling steps (default: 32)")
    parser.add_argument("--cfg", type=float, default=6.5, help="CFG scale (default: 6.5)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    parser.add_argument("--output", default="output.png", help="Output file path")

    args = parser.parse_args()
    base_url = args.url.strip()

    characters = []
    if args.recipe and os.path.exists(args.recipe):
        with open(args.recipe, "r") as f:
            recipe_data = json.load(f)
            args.scene = recipe_data.get("scene", args.scene)
            characters = recipe_data.get("characters", [])
    else:
        for char_str in args.char:
            characters.append(parse_char_arg(char_str))

    if not characters:
        print("Error: No characters provided. Use one or more --char arguments or a --recipe JSON file.")
        sys.exit(1)

    print(f"Loaded {len(characters)} character(s) for scene generation:")
    for c in characters:
        print(f" - {c['name']} (ref: {c['ref']}, pos: {c.get('pos', 'auto')})")

    # 1. Compute spatial layout
    calculate_auto_positions(characters, args.width, args.height)

    # 2. Generate feathered masks
    mask_dir = "/tmp/jericho_dynamic_masks"
    os.makedirs(mask_dir, exist_ok=True)
    mask_paths = {}
    for c in characters:
        m_path = os.path.join(mask_dir, f"mask_{c['name']}.png")
        create_mask_file(c['pos_box'], args.width, args.height, m_path)
        mask_paths[c['name']] = m_path

    # 3. Upload references and masks to GPU
    print("\nUploading character sheets and spatial masks...")
    uploaded_refs = {}
    uploaded_masks = {}
    for c in characters:
        uploaded_refs[c['name']] = upload_image(base_url, c['ref'])
        uploaded_masks[c['name']] = upload_image(base_url, mask_paths[c['name']])

    # 4. Build regional workflow
    print("\nBuilding dynamic regional conditioning workflow...")
    workflow = build_universal_workflow(
        args.scene,
        characters,
        uploaded_refs,
        uploaded_masks,
        width=args.width,
        height=args.height,
        steps=args.steps,
        cfg=args.cfg,
        seed=args.seed
    )

    # 5. Queue and download
    prompt_id = queue_prompt(base_url, workflow)
    poll_and_download(base_url, prompt_id, args.output)

if __name__ == "__main__":
    main()
