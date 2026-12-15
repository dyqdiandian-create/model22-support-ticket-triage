#!/usr/bin/env python3
"""Single-file runner. OpenAI-compatible endpoint via env vars; key never stored in repo."""
import json, os, sys, urllib.request
SYSTEM = open(os.path.join(os.path.dirname(__file__), "system_prompt.txt"), encoding="utf-8").read()
def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    base = os.environ.get("MODEL_API_BASE", "https://api.openai.com/v1")
    model = os.environ.get("MODEL_NAME", "gpt-4o-mini")
    key = os.environ.get("MODEL_API_KEY", "")
    body = json.dumps({"model": model, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": " ".join(sys.argv[1:])}]}).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=120) as r:
        print(json.load(r)["choices"][0]["message"]["content"])
if __name__ == "__main__":
    main()
