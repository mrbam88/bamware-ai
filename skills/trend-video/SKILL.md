---
name: trend-video
description: Make a realistic AI video of real people performing a viral trend clip (e.g. "Hotel Lobby"): likeness from photos, lip sync and moves from the original footage. Use when asked to put someone in a trend or music video, make a family trend video, or iterate on one.
---

# Trend video: real people, real performance

The product is **likeness**, then **sync**. Every choice below serves one of the
two. Proven on the 2026-09 Hotel Lobby spike (#57). Every run, cost and
gotcha is in `docs/video-gen-spike.md`, and the business case is in
`docs/family-video-prd.md` plus `docs/family-video-market.md`.

## Rules

- **Spend:** quote before every paid render (AGENTS.md $20 rule). Keys:
  `bash scripts/video-spike/keys.sh` → vault `/bamware/video-spike/*`.
- **Privacy:** photos and renders stay in `~/Movies/video-spike/`. This repo is
  public: scripts and findings only, no faces, no names.
- **Preview first:** any new size, step count or framing gets a short preview
  before a long render.
- **Iterate one clip** (~10 s) until Bilal calls it done. Show each version,
  ask what's off, and change one thing at a time.
- **Consent and rights:** the family's consent for their likeness. Trend
  songs and footage are unlicensed for commercial use (market doc §4).

## The recipe that works (2026-09-30, Bilal: "this is really what I was looking for")

**Two people = one pass.** Give ONE model the original clip and both people;
never render them separately and stitch. Three models pass, all on the same
15 s (`docs/video-gen-spike.md`, overnight #2):

| Model | Inputs | Cost / 15 s | Notes |
|---|---|---|---|
| Higgsfield Genjutsu Motion Transfer (`higgs_genjutsu.py`) | original clip (4–30 s) + one reference sheet per person (face, full body front/back, second face; back views via local FLUX) | $10.21 at 720p, $4.77 at 480p (web app ≈ half) | safe premium; prompt assigns left/right and holds it "through every cut" |
| DreamActor M2 (`fal_simple.py fal-ai/bytedance/dreamactor/v2`) | one FLUX still of both in the booth + original clip | $0.75 | cheapest by far; background comes from the still |
| Kling O1 edit (`fal_kling_o1_edit.py`) | original clip ≤10 s per call + elements + start photos as `--image` ("dressed exactly as in @Image1") | $2.51 | 1080p; the outfit anchoring is required |

**One command (first take):**
```
# once per person (free; the back view is generated locally if not given)
python3 scripts/video-spike/make_sheet.py him.jpg --face FACE.jpg --body FULLBODY.png --face2 FACE2.jpg --describe "hair, clothes"
# the video (quote first with --dry-run; URL or file; >30 s is split at a scene cut)
bash scripts/video-spike/higgs_env.sh scripts/video-spike/trend_video.py SOURCE START DUR out.mp4 \
  --left "who + clothes" --left-sheet him.jpg --right "who + clothes" --right-sheet her.jpg \
  [--height-ref both.png --height "he is six feet, she is five foot four"] [--resolution 720p]
```
It cuts, prompts, calls Higgsfield per part, retimes, lays the song back on
and posts to Discord. Manual steps behind it: cut the clip at a camera cut →
make the reference sheets or the booth still (free, local) → one call per
model → lay the original song back on → label and post
(`discord_upload.sh`, `LABEL=`). Everything below
this line is the earlier per-person pipeline, kept for the parts that still
apply (likeness refs, grade, harness).

## Public-figure parody remake (2026-11-29, Bilal: "decent work")

Hosted swap tools (Higgsfield, Seedance, Kling) refuse famous faces on purpose;
do not route around them. The chain that works and stays on the brief (same
dance, same song), all in `scripts/video-spike/`, driven from the build server:

1. Cut one shot, at most 8.7 s. Retime to 24 fps without dropping frames
   (`setpts=PTS*25/24,fps=24`); a 25 fps source otherwise jumps once a second.
2. `xai_env.sh xai_video.py edit SRC OUT --prompt ...` ($0.05/s). Name the
   people AND describe hair, face shape and clothes; ask for the face to stay
   identical from first frame to last. Render three takes, sheet each face
   across the clip, pick the best.
3. `fal_env.sh fal_topaz.py IN OUT --model "Starlight Sharp"` to 1080p
   ($0.02/s). "Starlight Precise 2.5" is sharper but shimmers.
4. FaceFusion identity pass, lips excluded (M3 only: Apple GPU).
5. Retime back (`setpts=PTS*24/25,fps=25`) and lay the original audio on.
6. Before sending: motion checks against the source (dance-match and shimmer,
   `docs/video-gen-spike.md`), a face sheet, then post with an "AI parody"
   label and my own score. Bilal scores after.

Never deliver a different scene in place of the remake that was asked for.
Keyframe pins freeze the motion; do not use them for dance.

## Tool routing (per-person tools; retired for two-person videos)

| Need | Tool | Why |
|---|---|---|
| Lip sync and moves, per person | **Kling v3 Pro Motion Control** (`fal_kling_motion.py`, $0.168/s) with a face lock (`--face-front/--face-ref`) | copies mouth and motion frame by frame; one person per clip (rejects two) |
| Likeness, both people in one pass | **Kling O1 edit** (`fal_kling_o1_edit.py`, $0.168/s, 3–10 s) | best faces and one consistent scene, but it re-imagines the performance (sync loose, cuts shifted) and keeps the source bodies' heights. Use its frames as start images |
| Free, local | Wan 2.2 Animate on ComfyUI (`wan_animate_replace.py`) | proves the method; ~10 min of M3 time per second at 480p |
| Avoid | hosted Wan replace on fal.ai; the RunPod bootstrap | no control inputs / never ran |

## Steps

1. **Driving clip:** the official source at the highest resolution
   (`yt-dlp`, 4K), cut to the trend window (align a reference Reel's audio to
   the original to find it). Prefer stretches with subtle motion and space
   between the performers. Detect the camera cuts (ffmpeg scene score). Done
   when the window, the cut times and one vertical crop per performer exist.
2. **References:** only the curated photos Bilal provides. Face crops (a
   frontal plus 1–2 angles, glasses as worn), and one start image per person
   that is a *real* photo or an O1 frame, with FLUX edits (`flux_keyframe.py
   --image`) for outfit, bling, clear glasses or an orange background. Check
   the face is unchanged after every edit. Done when each person has a face
   lock plus a start image.
3. **Render per person:** Kling Motion Control on each vertical crop. The
   prompt states age, height and "subtle slow hip-hop moves, lips mouthing
   every word". Done when both clips exist and each face matches the photos.
4. **Stitch:** `composite_scaled.py`: cutouts (cached masks), per-shot clean
   plates (one FLUX "remove all people, no floor, same vignette" plate per
   camera shot), widescreen canvas (`--canvas-x0 0 --canvas-w 3840`), a little
   space (`--space`), height-true scale from the real heights (`--left-cm
   --right-cm`). Done when both bodies reach the frame edge, one mic shows,
   and the taller person reads taller in every shot.
5. **Finish:** a film grade (the ffmpeg `eq/colorbalance/curves/noise/vignette`
   line in `docs/video-gen-spike.md`), then `discord_upload.sh
   "caption|file"` (auto-fits 10 MB). Log the run in the spike doc's results
   table. Done when Discord returns 200 and the row is committed.

## Gotchas that cost hours

- **Two performers = a multi-subject model, one pass.** Kling Motion
  Control, Wan Animate and Act-Two animate ONE person by design. Stitching two
  solo renders looked glitchy and unsynced, and that route is retired
  (Bilal, 2026-09-29). Use a two-person swap (Higgsfield Genjutsu Motion
  Transfer) or Seedance with consented real-person verification. See the
  retrospective in `docs/video-gen-spike.md`.

- Kling Motion Control rejects any clip with two people: "No complete upper
  body detected".
- Kling Motion Control can silently return a clip shorter than its driver
  (her 20 s run came back 11.2 s; the 8.8 s re-render of the rest came back
  3.7 s). Both stops fell exactly on camera cuts (11.2 s, 14.92 s wide shot),
  so render one shot per call when a clip spans hard cuts. Check durations
  before stitching; `composite_scaled.py` refuses mismatched lengths.
- Kling O1 one-pass is inconsistent across shots: overnight it left an
  original performer in 6 of 9 shots. Anchor outfits with the start photos as
  `--image` refs ("dressed exactly as in @Image1"), and review a contact sheet
  per shot before splicing; face-match scores are too noisy on wide shots.
- O1's picture can run early against the kept song. Compare cut times
  (`cut_offset.py`), but a re-sync won't restore its loose lip sync.
- Per-person renders have unrelated scales: always stitch height-true, and
  clamp turned-away heads (the ±15% rule in `composite_scaled.py`).
- MPS: SAM2 must run in fp32; outputs over ~480×832×49 frames come back
  silently black; the ComfyUI and mlx-serve memory caps need
  `--max-resident-mem 27GB`.
- `mlx-serve pull` skips subfolders: use `hf_fetch.py`.
- Template references that work: the Amen and Godfather Reels (widescreen,
  film look, natural scale). The Obama Short scales one person too big. The "Power" Reel re-grades the orange set to a moody amber to fit the show: the grade can carry a theme.
