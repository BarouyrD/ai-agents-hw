"""Homework 1: one Endpoint run, ten Sana images, timings in metrics.json.

Run it right after you click Create on the Endpoint. It polls /v1/models until the model
answers (ready_wait_s), generates the ten scenes in prompts.json one after another
(latency_s[]), and writes PNGs + metrics.json in the lesson 05 schema.

request / wait_ready / interval are adapted from the course's code/common.py.
"""
import argparse
import base64
import hashlib
import json
import os
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path

HERE = Path(__file__).parent
ENV_FILE = HERE.parent / ".env"


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def interval(start, finish):
    a, b = (datetime.fromisoformat(s.replace("Z", "+00:00")) for s in (start, finish))
    if a.tzinfo is None or b.tzinfo is None or b < a:
        raise ValueError("timestamps need a timezone (e.g. ...Z) and chronological order")
    return (b - a).total_seconds()


def load_env():
    """BASE_URL and TOKEN from the environment, then ../.env, then a prompt."""
    values = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip("'\"")
    base = os.getenv("BASE_URL") or values.get("BASE_URL") or input("Endpoint HTTPS URL: ")
    token = os.getenv("TOKEN") or values.get("TOKEN") or getpass("Endpoint token: ")
    base = base.strip().rstrip("/").removesuffix("/v1")
    if "://" not in base:
        base = "https://" + base
    if not base.startswith("https://") or not token.strip():
        raise SystemExit("Need an https:// BASE_URL and a TOKEN")
    return base, token.strip()


def request(base, token, route, body=None, timeout=30):
    headers = {"Authorization": f"Bearer {token}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        base + route, headers=headers, data=None if body is None else json.dumps(body).encode()
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)


def wait_ready(base, token, deadline_s=900):
    """Poll /v1/models until it returns a model list. RUNNING != model loaded (502 meanwhile)."""
    deadline = time.monotonic() + deadline_s
    last = None
    while time.monotonic() < deadline:
        try:
            data = request(base, token, "/v1/models", timeout=30)
            if isinstance(data, dict) and data.get("data"):
                return
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 502, 503, 504):
                raise
            last = f"HTTP {exc.code}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last = repr(exc)
        time.sleep(2)
    raise TimeoutError(f"Not ready after {deadline_s}s (last: {last}). Check logs, STOP the Endpoint.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--created-at", required=True, help="UTC time you clicked Create, e.g. 2026-11-28T10:00:00Z")
    p.add_argument("--running-at", help="UTC time the status became RUNNING (default: now, so launch at RUNNING)")
    p.add_argument("--prompts", type=Path, default=HERE / "prompts.json")
    a = p.parse_args()
    a.running_at = a.running_at or utc_now()

    cfg = json.loads(a.prompts.read_text())
    base, token = load_env()
    out = HERE / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True)

    m = {
        "schema_version": 1,
        "mode": "endpoint",
        "startup_s": interval(a.created_at, a.running_at),
        "ready_wait_s": None,
        "load_s": None,
        "latency_s": [],
        "lifecycle": {"created_at": a.created_at, "running_at": a.running_at},
        "config": cfg,
        "assets": [],
        "status": "running",
    }
    try:
        print("Waiting for the model to load ...")
        start = time.perf_counter()
        wait_ready(base, token)
        m["ready_wait_s"] = round(time.perf_counter() - start, 3)
        m["lifecycle"]["ready_at"] = utc_now()
        print(f"Ready after {m['ready_wait_s']} s (script start -> /v1/models 200)")

        params = {k: cfg[k] for k in ("model", "size", "num_inference_steps", "guidance_scale", "negative_prompt", "seed")}
        for i, s in enumerate(cfg["scenes"]):
            prompt = f"{cfg['character']} {s['scene']}. {cfg['style']}"
            body = {**params, "prompt": prompt, "n": 1, "response_format": "b64_json"}
            t0 = time.perf_counter()
            payload = request(base, token, "/v1/images/generations", body, timeout=300)
            dt = round(time.perf_counter() - t0, 3)
            png = base64.b64decode(payload["data"][0]["b64_json"], validate=True)
            if not png.startswith(b"\x89PNG"):
                raise ValueError("Expected a PNG response")
            path = out / f"asset-{i:02d}-{s['name']}.png"
            path.write_bytes(png)
            m["latency_s"].append(dt)
            m["assets"].append({"file": path.name, "prompt": prompt, "bytes": len(png),
                                "sha256": hashlib.sha256(png).hexdigest()})
            print(f"[{i + 1}/{len(cfg['scenes'])}] {path.name}  {dt:.2f} s")
        m["status"] = "completed"
    except BaseException:
        m["status"] = "failed"
        raise
    finally:
        m["lifecycle"]["gen_finished_at"] = utc_now()
        (out / "metrics.json").write_text(json.dumps(m, indent=2) + "\n")
        print(f"\nmetrics: {out / 'metrics.json'}")
        if m["latency_s"]:
            print(f"median t_gen: {statistics.median(m['latency_s']):.3f} s over {len(m['latency_s'])} assets")
        print("\n" + "=" * 60 + f"\n  STOP THE ENDPOINT NOW  (finished {m['lifecycle']['gen_finished_at']})\n" + "=" * 60)


if __name__ == "__main__":
    main()
