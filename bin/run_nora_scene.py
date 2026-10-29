#!/usr/bin/env python3
"""
One-Command Nora Scene Generator.
Reads your custom prompt from a text file (Hebrew or English),
automatically translates Hebrew to English if needed,
ensures a live Colab T4 GPU tunnel exists,
and generates the image using Nora's dual canonical face and body references.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

WORKSPACE_ROOT = "/mnt/sdcard/ReadEra/Backups/Jericho"
PROMPT_FILE = os.path.join(WORKSPACE_ROOT, "prompt.txt")
DUAL_CLIENT_SCRIPT = os.path.join(WORKSPACE_ROOT, "bin/generate_sdxl_dual_reference.py")
DEPLOY_SCRIPT = os.path.join(WORKSPACE_ROOT, "bin/deploy_lustify_full_pipeline.py")

DEFAULT_FACE_REF = os.path.join(WORKSPACE_ROOT, "ref/portraits_clean/portrait_nora_face_crop.png")
DEFAULT_BODY_REF = os.path.join(WORKSPACE_ROOT, "ref/portraits_clean/nora_body_sheet_crop.png")

CANONICAL_NORA_BASE = (
    "Cinematic 35mm raw photograph of 19yo ancient Canaanite noblewoman Nora, "
    "extraordinarily voluptuous hourglass figure, tiny narrow waist, massive heavy prominent bust, "
    "wide hips, honey blonde wavy hair with delicate side braids, ancient stone chamber, "
    "soft dramatic chiaroscuro lighting, natural skin texture, visible pores, photorealistic, 8k resolution"
)

def contains_hebrew(text):
    return any("\u0590" <= char <= "\u05ea" for char in text)

def translate_hebrew_to_english(text):
    print("  [🌐] Hebrew prompt detected. Translating to English for diffusion conditioning...")
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=iw&tl=en&dt=t&q=" + urllib.parse.quote(text)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translated = "".join([part[0] for part in data[0] if part[0]])
            print(f"  [✓] Translated: \"{translated}\"")
            return translated
    except Exception as e:
        print(f"  [⚠️] Translation API warning: {e}. Passing raw text.")
        return text

def test_tunnel(url):
    if not url:
        return False
    try:
        req = urllib.request.Request(f"{url.rstrip('/')}/system_stats", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            return resp.status == 200
    except Exception:
        return False

def get_or_start_colab_tunnel():
    print("[1/3] Checking Colab GPU tunnel status...")
    
    # 1. Check existing URL if present in client script
    if os.path.exists(DUAL_CLIENT_SCRIPT):
        with open(DUAL_CLIENT_SCRIPT, "r") as f:
            content = f.read()
            m = re.search(r'DEFAULT_URL\s*=\s*"([^"]+)"', content)
            if m:
                existing_url = m.group(1)
                if test_tunnel(existing_url):
                    print(f"  [✓] Active tunnel found and verified: {existing_url}")
                    return existing_url

    # 2. Check if a Colab session is running
    print("  Tunnel is offline. Checking Colab session...")
    out = subprocess.run(["colab", "sessions"], capture_output=True, text=True).stdout
    session_name = "sdxl"
    if "No active sessions" in out or "Pruned" in out:
        print("  Starting a new Colab T4 session ('sdxl')...")
        subprocess.run(["colab", "new", "-s", session_name, "--gpu", "T4"], check=True)
    
    # Upload and run deployment script
    print("  Deploying ComfyUI + Lustify SDXL on Colab T4...")
    subprocess.run(["colab", "upload", "-s", session_name, DEPLOY_SCRIPT, "/content/deploy_lustify_full_pipeline.py"], check=True)
    
    launch_code = (
        'import subprocess; '
        'subprocess.Popen(["python3", "/content/deploy_lustify_full_pipeline.py"], '
        'stdout=open("/tmp/deploy_lustify.log", "w"), stderr=subprocess.STDOUT, start_new_session=True); '
        'print("DEPLOY_STARTED")'
    )
    p = subprocess.Popen(["colab", "exec", "-s", session_name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p.communicate(input=launch_code)
    
    print("  Waiting for ComfyUI and Cloudflare tunnel initialization (~60s)...")
    for _ in range(30):
        time.sleep(5)
        # Read tunnel url from remote
        read_code = 'import os; print(open("/tmp/tunnel_url.txt").read() if os.path.exists("/tmp/tunnel_url.txt") else "")'
        check_proc = subprocess.Popen(["colab", "exec", "-s", session_name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, _ = check_proc.communicate(input=read_code)
        match = re.search(r"https://[-a-zA-Z0-9_.]+\.trycloudflare\.com", out)
        if match:
            new_url = match.group(0)
            if test_tunnel(new_url):
                print(f"  [🎉] Live tunnel established: {new_url}")
                # Save into client script
                with open(DUAL_CLIENT_SCRIPT, "r") as f:
                    script_text = f.read()
                script_text = re.sub(r'DEFAULT_URL\s*=\s*"[^"]+"', f'DEFAULT_URL = "{new_url}"', script_text)
                with open(DUAL_CLIENT_SCRIPT, "w") as f:
                    f.write(script_text)
                return new_url
                
    raise RuntimeError("Timed out waiting for Colab tunnel to initialize.")

def main():
    parser = argparse.ArgumentParser(description="One-Command Nora Scene Generator")
    parser.add_argument("--prompt-file", default=PROMPT_FILE, help="Path to text file containing prompt")
    parser.add_argument("--output", default=None, help="Output image path")
    parser.add_argument("--steps", type=int, default=28, help="Sampling steps")
    parser.add_argument("--cfg", type=float, default=4.0, help="CFG scale")
    args = parser.parse_args()

    # Read prompt file
    if not os.path.exists(args.prompt_file):
        with open(args.prompt_file, "w", encoding="utf-8") as f:
            f.write("# Write your scene description here in Hebrew or English:\nשוכבת בנינוחות על כריות צמר עתיקות, לבושה צעיפי פשתן עדינים, מבט ישיר אל המצלמה\n")
        print(f"Created template prompt file at: {args.prompt_file}")

    with open(args.prompt_file, "r", encoding="utf-8") as f:
        raw_lines = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
        user_scene = " ".join(raw_lines)

    if not user_scene:
        print(f"Error: Prompt file '{args.prompt_file}' is empty. Write your scene description in it and rerun.")
        sys.exit(1)

    print(f"\n[📖] Read description from '{args.prompt_file}':\n     \"{user_scene}\"")

    # Translate Hebrew if needed
    if contains_hebrew(user_scene):
        user_scene_en = translate_hebrew_to_english(user_scene)
    else:
        user_scene_en = user_scene

    full_prompt = f"{CANONICAL_NORA_BASE}, {user_scene_en}"

    # Verify or start tunnel
    tunnel_url = get_or_start_colab_tunnel()

    # Determine output file path
    if not args.output:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = os.path.join(WORKSPACE_ROOT, f"images/nora_scene_{timestamp}.png")

    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    # Run Dual Reference Generation
    print(f"\n[2/3] Submitting Dual-Reference (Face + Body) workflow to {tunnel_url}...")
    cmd = [
        sys.executable,
        DUAL_CLIENT_SCRIPT,
        "--url", tunnel_url,
        "--face-ref", DEFAULT_FACE_REF,
        "--body-ref", DEFAULT_BODY_REF,
        "--face-weight", "0.75",
        "--body-weight", "0.45",
        "--width", "832",
        "--height", "1152",
        "--steps", str(args.steps),
        "--cfg", str(args.cfg),
        "--prompt", full_prompt,
        "--output", args.output
    ]
    
    res = subprocess.run(cmd)
    if res.returncode == 0 and os.path.exists(args.output):
        print(f"\n[3/3] 🎉 Generation Complete!")
        print(f"      Image saved to: {args.output}")
    else:
        print(f"\n[❌] Generation failed with exit code {res.returncode}.")

if __name__ == "__main__":
    main()
