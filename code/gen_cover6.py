#!/usr/bin/env python3
"""Book6 cover base image via the GPT channel (cover-format-preflight hard rule 0).

Model: gpt-image-2.6-sunburst on the fleet gateway (John 2026-12-11: unify to
GPT 2.6; the 2.5 base is backed up in book6-evalsafety/cover-backup-2.5-20261211/).
Explicit size 1920x2560, native output, JPEG route (the 12-cover redo found
urllib truncates large response bodies and PNG large responses break the
stream, so curl + JPEG output, as in covers/work-gen-covers34-gpt26.py).
Timing is recorded for the fleet generation-efficiency log.
"""
import base64
import hashlib
import json
import os
import subprocess
import time

RAW = os.path.expanduser("~/workspace/tutorial-book/covers/raw")
OUT = os.path.join(RAW, "media-generation-cover6-gpt26-raw.jpg")
BOOK_DIR = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
BOOK_COPY = os.path.join(BOOK_DIR, "cover-book6-base-raw-gpt26.jpg")
MODEL = "gpt-image-2.6-sunburst"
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
    body = json.dumps({"model": MODEL, "prompt": PROMPT,
                       "size": "1920x2560", "n": 1,
                       "output_format": "jpeg", "output_compression": 90})
    resp_path = OUT + ".resp.json"
    t0 = time.time()
    # curl, not urllib: urllib truncated a ~9 MB response body mid-read
    # (IncompleteRead) on the 12-cover book2 attempt; curl handles large bodies.
    cmd = ["curl", "-sS", "--max-time", "900",
           "-H", "Authorization: Bearer %s" % token,
           "-H", "Content-Type: application/json",
           "-H", "User-Agent: Mozilla/5.0",
           "-d", body, base + "/v1/images/generations", "-o", resp_path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=920)
    elapsed = time.time() - t0
    if r.returncode != 0:
        print("curl failed rc=%d: %s" % (r.returncode, r.stderr[:400]))
        return 1
    out = json.load(open(resp_path))
    data = out.get("data", [{}])[0]
    model_used = out.get("model") or data.get("model") or MODEL
    print("model:", model_used, "| elapsed_s:", round(elapsed, 1),
          "| keys:", list(data.keys()), flush=True)
    if data.get("b64_json"):
        raw = base64.b64decode(data["b64_json"])
    elif data.get("url"):
        url_path = OUT + ".url.bin"
        r2 = subprocess.run(["curl", "-sS", "--max-time", "300", "-o", url_path,
                             data["url"]], capture_output=True, text=True,
                            timeout=320)
        if r2.returncode != 0:
            print("url fetch failed:", r2.stderr[:300])
            return 1
        raw = open(url_path, "rb").read()
        os.remove(url_path)
    else:
        print("no image payload:", json.dumps(out)[:500])
        return 1
    with open(OUT, "wb") as fh:
        fh.write(raw)
    with open(BOOK_COPY, "wb") as fh:
        fh.write(raw)
    sha = hashlib.sha256(raw).hexdigest()
    print("wrote", OUT, len(raw), "bytes sha256", sha, flush=True)
    print("book-dir copy:", BOOK_COPY, flush=True)
    meta = {"model": model_used, "model_requested": MODEL,
            "size_requested": "1920x2560", "output_format": "jpeg",
            "output_compression": 90, "elapsed_s": round(elapsed, 1),
            "sha256": sha, "bytes": len(raw), "prompt": PROMPT}
    with open(OUT + ".json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    with open(BOOK_COPY + ".json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
