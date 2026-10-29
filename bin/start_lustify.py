#!/usr/bin/env python3
"""
Single-command Lustify starter:
Ensures session & ComfyUI are up, sets up a fresh verified Cloudflare tunnel,
and outputs ONLY the working URL.
"""
import subprocess
import time
import re
import sys

SESSION_NAME = "sdxl"

def exec_code(code):
    p = subprocess.Popen(["colab", "exec", "-s", SESSION_NAME], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, _ = p.communicate(input=code)
    return out

def main():
    # 1. Verify Colab session exists
    out = subprocess.run(["colab", "sessions"], capture_output=True, text=True).stdout
    if "No active sessions" in out or "Pruned" in out or SESSION_NAME not in out:
        subprocess.run(["colab", "new", "-s", SESSION_NAME, "--gpu", "T4"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 2. Setup / verify ComfyUI + Cloudflare tunnel on remote
    remote_code = '''
import subprocess, time, re, os, urllib.request

# Ensure ComfyUI is running
if "main.py" not in subprocess.getoutput("ps aux | grep main.py"):
    subprocess.Popen(
        ["python3", "/content/ComfyUI/main.py", "--listen", "0.0.0.0", "--port", "8188", "--use-pytorch-cross-attention"],
        stdout=open("/tmp/comfy_server.log", "w"),
        stderr=subprocess.STDOUT,
        start_new_session=True
    )
    time.sleep(10)

# Restart tunnel cleanly
subprocess.run("pkill -9 cloudflared", shell=True)
time.sleep(1)

proc = subprocess.Popen(
    ["cloudflared", "tunnel", "--url", "http://127.0.0.1:8188"],
    stdout=open("/tmp/cloudflared.log", "w"),
    stderr=subprocess.STDOUT,
    start_new_session=True
)

url = ""
for _ in range(15):
    time.sleep(1)
    if os.path.exists("/tmp/cloudflared.log"):
        txt = open("/tmp/cloudflared.log").read()
        m = re.findall(r"https://[-a-zA-Z0-9_.]+\\.trycloudflare\\.com", txt)
        if m:
            url = m[-1]
            break

# Wait until responsive
ok = False
for _ in range(15):
    time.sleep(1)
    try:
        if urllib.request.urlopen(url, timeout=5).getcode() == 200:
            ok = True
            break
    except:
        pass

print(f"LIVE_URL:{url}" if ok else "FAILED")
'''

    res = exec_code(remote_code)
    m = re.search(r"LIVE_URL:(https://[-a-zA-Z0-9_.]+\.trycloudflare\.com)", res)
    if m:
        print(m.group(1))
        sys.exit(0)
    else:
        sys.stderr.write("Failed to start tunnel.\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
