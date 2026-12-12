#!/usr/bin/env python3
"""Push book6 repo to GitHub via the Git Data API (single commit).

Direct git push is blocked in this sandbox (no credential for git HTTPS),
so use the github_api.py helper (Contents/Git Data API) instead:
one blob per file, one tree, one commit, one ref update.
"""
import base64
import json
import os
import subprocess
import sys
import time

HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.github-api/bin/github_api.py")
OWNER, REPO = "johngai19", "ai-eval-security"
ROOT = os.path.expanduser("~/workspace/tutorial-book/book6-evalsafety")
MSG = ("第 6 本 Colab notebook 扩容至卷首与跑批规格规模（John 2026-12-12 令）："
       "共享数据资产 datasets.py（判定集 40／轨迹 20×3／RAG 30／巡检 20／文档 10+10／"
       "防御三类各 20+10／人工攻击 12）；judge 补 PairwiseJudge 与忠实度判定、"
       "校准补边际口径 kappa、agent_eval 补 pass^k 组合口径、redteam 探针扩至 40 条"
       "（8 类×5）并加分级、新增 targets 客服问答真实目标与 garak 报告解析；"
       "12 份 notebook 全部按实测口径重写（ch05/ch07/ch08/ch10/ch12/ch19/ch24 判定与"
       "攻击走 Gemini 实时，ch17 garak 四组核心探针打 Qwen2.5-1.5B）；测试 26/26 过")

SKIP_DIRS = {".git", ".venv", "__pycache__"}
SKIP_SUFFIX = (".pyc",)


def api(*args, body=None):
    """Run the helper; return parsed result dict. Retry on 403/5xx."""
    for attempt in range(1, 4):
        cmd = [HELPER, *args]
        if body is not None:
            tmp = "/tmp/book6-gh-body.json"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(body, f)
            cmd.append(tmp)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError:
            print("  non-JSON output:", r.stdout[:300], r.stderr[:300],
                  flush=True)
            out = {"status": 0}
        status = out.get("status", 0)
        if status in (200, 201):
            return out["result"]
        print(f"  attempt {attempt} {args[0]} {args[1] if len(args)>1 else ''} "
              f"-> status {status}: {str(out.get('result'))[:200]}", flush=True)
        time.sleep(5 * attempt)
    raise SystemExit(f"API call failed after retries: {args}")


def collect_files():
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in sorted(filenames):
            if fn.endswith(SKIP_SUFFIX):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            files.append((rel, full))
    return files


def main():
    files = collect_files()
    print(f"{len(files)} files to upload", flush=True)
    entries = []
    for rel, full in files:
        data = open(full, "rb").read()
        blob = api("post", f"/repos/{OWNER}/{REPO}/git/blobs",
                   body={"content": base64.b64encode(data).decode("ascii"),
                         "encoding": "base64"})
        entries.append({"path": rel, "mode": "100644",
                        "type": "blob", "sha": blob["sha"]})
        print(f"  blob {rel} ({len(data)} bytes)", flush=True)
        time.sleep(0.3)
    tree = api("post", f"/repos/{OWNER}/{REPO}/git/trees",
               body={"tree": entries})
    print("tree:", tree["sha"], flush=True)
    head = api("get", f"/repos/{OWNER}/{REPO}/git/ref/heads/main")
    parent = head["object"]["sha"]
    print("parent:", parent, flush=True)
    commit = api("post", f"/repos/{OWNER}/{REPO}/git/commits",
                 body={"message": MSG, "tree": tree["sha"],
                       "parents": [parent]})
    print("commit:", commit["sha"], flush=True)
    ref = api("patch", f"/repos/{OWNER}/{REPO}/git/refs/heads/main",
              body={"sha": commit["sha"]})
    print("ref:", ref["ref"], ref["object"]["sha"], flush=True)
    print("PUSH DONE", commit["sha"], flush=True)


if __name__ == "__main__":
    main()
