# Homework 1 notes: Module 1 and what we did

Module 1, "Consistent Media Generation on Serverless GPUs". Course pages: `~/projects/production-ai-agents-for-media-generation/01-consistent-media-generation-on-serverless-gpus/`.

## What each lesson was about

| Lesson | Topic | Main takeaway |
|---|---|---|
| 1.1 Landscape | Modalities (image, video, voice, music), model families, licences, open vs closed models, how to pick a GPU | Every asset is a decision: task → model → GPU → cost per asset. Video is the expensive one. Write a short "model decision record". |
| 1.1b Consistency | Five kinds of consistency, what a seed does, keeping a character (Emma) the same | Same model + settings + seed gives the same image. A prompt and a seed alone can't keep a character identical across scenes. |
| 1.2 First generation | Create a Sana Endpoint from the Serverless AI Cookbook template and call it from a notebook | RUNNING doesn't mean the model is loaded: poll `/v1/models` until it answers. Stop the Endpoint afterwards, because it bills while RUNNING. |
| 1.3 Containers | Five Dockerfile fixes: base image and platform, pinned deps, weights downloaded at start (not baked into the image), no secrets in the image, outputs to a volume | You only need your own image when the template doesn't do what you need. |
| 1.4 Serving vs batch | Endpoint (always on, answers requests) vs Job (runs a batch, then stops by itself). Santa's animated cards as a Job, with results in an Object Storage bucket | Endpoint: interactive, low volume. Job: batch, pays the startup once, stops itself. Set up the `nebius` CLI and the bucket. |
| 1.5 Measuring costs | Split time into startup, ready/load and generation, then turn it into money | `c = rate × median(t_gen)`, `F = rate × (startup + ready)`, `cost/asset(N) = F/N + c`. At large N only `c` matters, at small N startup dominates. Spot (preemptible) is roughly half the price. |

## What the homework asked
Pick an idea, a model and a modality. Run it on a Serverless GPU, generate several assets in one run, measure the timings in the lesson 1.5 `metrics.json` schema, and report the projected cost per asset at N = 1/10/100/1000.

## What we did
- **Idea:** "Fox's Gift Delivery": a red fox with brass spectacles and a green scarf delivers a different toy in 10 snowy storybook scenes (`prompts.json`). One fixed character description + style + seed keeps the fox consistent, and only the scene changes.
- **Model/GPU:** Sana 1.6B (1024×1024, 20 steps, guidance 4.5, seed 7) on the Cookbook Sana Endpoint template, preemptible L40S (`gpu-l40s-a`, `1gpu-8vcpu-32gb`) in `eu-north1`, at $0.7492/h.
- **One run** (`runs/20261128T203629Z/`): one startup, one model load, 10 images.

## How the code works
1. You click Create on the Endpoint and note the UTC time. When it shows RUNNING you start:
   `python3 hw1/run.py --created-at <UTC>`
2. `run.py` (standard library only) reads `BASE_URL`/`TOKEN` from `.env`, polls `/v1/models` until the model is ready (`ready_wait_s`), and then posts every scene to `/v1/images/generations` and times each call (`latency_s[]`). It saves the PNGs and `metrics.json` (lifecycle timestamps, config, sha256 of each asset). In the `finally` block it prints a big "STOP THE ENDPOINT NOW".
3. `python3 hw1/cost.py runs/<run>/metrics.json --price-per-hour 0.7492 --stopped-at <UTC>` applies the 1.5 cost model and writes `cost.json`. With `--stopped-at` it also gives the real bill, idle time included.

## Results (details in `answers.md`)
- startup 136 s, ready 55 s, median generation 2.17 s (the first call took 6 s as a warm-up)
- c = $0.00045/image, F = $0.040/run → $0.040 per image at N=1, $0.00049 at N=1000
- the real bill was 337 s = $0.07, because 120 s of it was idle time before and after the script

## What we learned
- Startup + load (~3 min) costs ~90× one image, so batch many assets per run.
- The idle Endpoint still bills: start the script right away and stop the Endpoint right after.
- We took the startup and ready times from `nebius ai logs --timestamps`, because the script started after the model had already loaded.
- Preemptible L40S was half the on-demand rate, and this run was faster than the lesson's example (136 s vs 225 s startup).
