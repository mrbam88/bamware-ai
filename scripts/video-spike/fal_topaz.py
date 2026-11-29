#!/usr/bin/env python3
"""Topaz video upscale on fal (fal-ai/topaz/upscale/video): $0.01/s up to 720p, $0.02/s up to 1080p, $0.08/s above.

Usage (via fal_env.sh): fal_topaz.py IN.mp4 OUT.mp4 [--factor 1.5] [--model Proteus] [--fps N] [--extra '{"recover_detail": 0.5}']
Models: Proteus (default), Starlight Precise 2.5, Starlight HQ, Starlight Sharp, Nyx, Gaia 2, ...
"""
import argparse
import json
import time
import urllib.request

import fal_client

p = argparse.ArgumentParser()
p.add_argument("src")
p.add_argument("out")
p.add_argument("--factor", type=float, default=1.5)
p.add_argument("--model", default="Proteus")
p.add_argument("--fps", type=int)
p.add_argument("--extra", default="{}")
a = p.parse_args()
t0 = time.time()
args = {"video_url": fal_client.upload_file(a.src), "upscale_factor": a.factor, "model": a.model, "H264_output": True,
        **json.loads(a.extra)}
if a.fps:
    args["target_fps"] = a.fps
r = fal_client.subscribe("fal-ai/topaz/upscale/video", arguments=args, with_logs=False)
urllib.request.urlretrieve(r["video"]["url"], a.out)
print(json.dumps({"out": a.out, "model": a.model, "wall_s": round(time.time() - t0)}))
