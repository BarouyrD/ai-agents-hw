# Homework 2: Media Agent, answers

Runs: 2026-12-08 (`eu-north1`). Executed notebooks with all outputs: `03-gpu-tools.ipynb` (Q1–Q3) and `04-judge-loop.ipynb` (Q4–Q6).
GPU: spot H100 (`gpu-h100-sxm`, `1gpu-16vcpu-200gb`), priced at **$2.07/h** (the H100 spot price from lesson 1.5, as the homework says).
Agent and judge LLM: `zai-org/GLM-5.3-Flash` on Nebius Token Factory (`MODEL_NAME`, with the 2.2 fallbacks for the agent).

| Q | Answer | What we measured |
|---|---|---|
| Q1 Tool calls with an Endpoint | **3** | `start_endpoint` → `generate_image` → `stop_endpoint` |
| Q2 Images from a Job | **4** | `len(options) == 4`. The first call with 6 prompts got a `ModelRetry` (MAX_OPTIONS = 4) and started no Job. The agent then sent 4 prompts, which made one Job |
| Q3 Cost per image with a Job | **$0.03** | `seconds = 210.9` → job_cost $0.1213 / 4 images = **$0.0303** |
| Q4 Judging with a shorter brief | **2** | `02-first-image` PASS, `2b_gift_under_stars` RETRY (the girl), `h100_k01_illustration` **PASS**: without the "no text" rule the judge accepts the signature |
| Q5 Judge consistency | **15** | 5/5 on each image, all 15 match the reference (PASS, RETRY, RETRY) |
| Q6 Reviews with one batch | **2** | `card.reviews` = the 2 images of the only batch, both RETRY; the second batch was refused, `card.clips = None`, so no video |

## Timings and costs
- **Endpoint (Q1):** created 19:59:09Z, RUNNING after 199.5 s (provisioning 87 s, image pull ~72 s), then the model loaded (`/v1/models` returned 503 at first). It took one image and was STOPPED 46 s after the stop call. Create → stopped was about 310 s ≈ **$0.18** (estimated from the notebook's timestamps). The Clean up cell deleted it.
- **Job (Q2/Q3):** `images-20261208-210442-1`, COMPLETED after 202 s (provisioning → running 142 s). Inside the Job: model load 51.1 s, then 4 images at 5.7 / 0.6 / 0.6 / 0.6 s (`out/jobs/images-20261208-210442/metrics.json`). Nearly all of the $0.12 is startup and load, and only ~4% is generation.
- **Token Factory:** the 2.4 notebook made about 30 judge calls plus two agent runs, a few cents.
- **Total GPU:** ≈ $0.30.

## Cleanup (2026-12-08 20:09Z)
`nebius ai endpoint list`: no endpoints. `nebius ai job list`: only COMPLETED Jobs (they don't bill). The test object was removed from the bucket. The Job's 4 images stay in `hw-2-bucket/jobs/` (a few MB of storage).

## Lesson-run extras (not asked, from the notebooks)
- Model comparison in 2.4 (original brief): GLM-5.3-Flash 3/3, Nemotron-3.5-Super-VL 3/3, MiniMax-M3.1-Flash 2/3 (it falsely rejected the good image). GLM was pinned: 0 false acceptances and the fewest tokens (4,648).
- The full loop with `max_batches=2`: batch 1 got 2× RETRY, batch 2 got a PASS, and then one video. This is exactly the path the lesson predicts.
