#!/usr/bin/env python3
"""Book6 cover base image via the GPT channel (cover-format-preflight hard rule 0).

Model: gpt-image-2.5-sunburst on the fleet gateway, explicit size 1920x2560.
Timing is recorded for the fleet generation-efficiency log.
"""
import base64
import hashlib
import json
import os
import time
import urllib.request

OUT = os.path.expanduser(
    "~/workspace/tutorial-book/book6-evalsafety/cover-book6-base-raw.png")
PROMPT = (
    "Photorealistic still life photograph, vertical composition, on a dark wooden desk "
    "against a deep dark teal-bronze background. In the lower two thirds: a brass balance "
    "scale with small brass weights, a cinnabar seal-paste box, a thread-bound paper dossier, "
    "and a small matte computer chip lying beside them. Soft side light from the left, "
    "gentle shadows, muted tones, restrained composition with generous empty dark space in "
    "the upper third of the frame. Realistic photography, calm and stately atmosphere, "
    "no text, no letters, no glowing elements, no neon, no screens, no people, "
    "no futuristic elements, no circuit boards."
)


def load_env():
    env = {}
    for line in open(os.path.expanduser(
            "~/workspace/custom-connectors/custom.litellm/.env")):
        line = line.strip()
        if line and "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k] = v.strip().strip('"').strip("'")
    return env


def main():
    env = load_env()
    tp = os.environ.get("HTTPS_PROXY", "")
    if tp:
        tp = tp.rsplit(":", 1)[0] + ":3130"
        os.environ.update(http_proxy=tp, https_proxy=tp,
                          HTTP_PROXY=tp, HTTPS_PROXY=tp)
    base = env["LITELLM_BASE"].rstrip("/")
    token = env["LITELLM_TOKEN"]
    t0 = time.time()
    body = json.dumps({"model": "gpt-image-2.5-sunburst", "prompt": PROMPT,
                       "size": "1920x2560", "n": 1}).encode()
    req = urllib.request.Request(
        base + "/v1/images/generations", data=body,
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        out = json.loads(resp.read())
    elapsed = time.time() - t0
    data = out.get("data", [{}])[0]
    model_used = out.get("model") or data.get("model") or "gpt-image-2.5-sunburst"
    print("model:", model_used, "| elapsed_s:", round(elapsed, 1),
          "| keys:", list(data.keys()))
    if data.get("b64_json"):
        raw = base64.b64decode(data["b64_json"])
    elif data.get("url"):
        with urllib.request.urlopen(data["url"], timeout=300) as r:
            raw = r.read()
    else:
        print("no image payload:", json.dumps(out)[:500])
        return 1
    with open(OUT, "wb") as fh:
        fh.write(raw)
    sha = hashlib.sha256(raw).hexdigest()
    print("wrote", OUT, len(raw), "bytes sha256", sha)
    meta = {"model": model_used, "size_requested": "1920x2560",
            "elapsed_s": round(elapsed, 1), "sha256": sha,
            "bytes": len(raw), "prompt": PROMPT}
    with open(OUT + ".json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
