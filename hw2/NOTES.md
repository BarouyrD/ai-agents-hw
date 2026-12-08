# Homework 2 notes: Module 2 and what we did

Module 2, "Multi-Agent Media Workflows". Course pages: `~/projects/production-ai-agents-for-media-generation/02-multi-agent-media-workflows/`.
Module 1 turned a GPU model into a service you call by hand. Module 2 lets an **agent** (an LLM with tools) call it, start and stop the GPUs itself, and adds a **judge** that checks each image before anything expensive happens.

## What each lesson was about

| Lesson | Topic | Main takeaway |
|---|---|---|
| 2.1 Environment preparation | `gen.py`: the Module 1 request code wrapped as `ImageGenerator` (Sana Endpoint) and `VideoGenerator` (Wan2.2 image→video Endpoint) | Two plain Python functions are all an agent needs as "tools": prompt in, file path out. |
| 2.2 Creating the media agent | A [PydanticAI](https://pydantic.dev/docs/ai/) `Agent` on Nebius Token Factory (OpenAI-compatible API, `GLM-5.3-Flash`) with the image and video tools. `NamedCallback` prints every `TOOL CALL`. The image goes back to the agent so it can look at it | The LLM writes better prompts than we do by hand. But an agent grading its own image is weak: it accepted an image that missed part of the idea. |
| 2.3 Starting and stopping GPUs | Tools `start_endpoint` / `stop_endpoint` built on `nebius-serverless`, plus `finally: stop_endpoints()`. A second agent makes up to 4 keyframe options in **one Job** (`job_gen.py` on the Module 1 worker image, results in the bucket) | **The agent decides *when*, our code decides *what costs money*:** GPU type, spot, disk, token, the limits (`MAX_OPTIONS`) and the cleanup. A tool can refuse with `ModelRetry`, which sends a message back to the LLM. A spot Job that gets preempted is created once more, and only once. |
| 2.4 Judge loop | A separate judge agent returns a typed `Review` (`PASS`/`RETRY` + problems + fix). We test it on 3 images with known verdicts (`CASES`) and compare 3 models. The judge becomes a `review_image` tool, and `gate()` in plain code blocks any video without a PASS. `Card` (passed as `deps`) is the run's memory: batches, reviews, clips | Test the judge before you trust it, and count false *acceptances* separately, because they are the expensive mistake. Put the rules in code, not in the prompt: the agent can't talk its way past `gate()`, can't re-ask the judge until it gets a PASS, and can't exceed `max_batches`. |

## What the homework asked
Run the lesson notebooks on a fixed idea (Leo's birthday card: a red bicycle with a bow, on a lawn, balloons on a fence, no people/text), with small changes. Each question reads one number from your own run. Answers: `answers.md`.

## What we did
- Copied the course code into `hw2/` (`gen.py`, `agent_utils.py`, `gpu_utils.py`, `job_gen.py`, both notebooks, `judge-fixtures/`), unchanged apart from the cells marked `# HW2`. It has its own `uv` environment (`pyproject.toml`). The notebooks load the repo-root env file (`NEBIUS_API_KEY`, `BUCKET`).
- **2.3 notebook:** Leo's idea; the Job agent asked for 6 prompts; we record the Job's `seconds` and added a cell that prints Q2/Q3.
- **2.4 notebook:** the judge prompt is now a template (`JUDGE_TEMPLATE.format(brief=...)`) so the brief can be swapped. HW cells at the end: Q4 (short brief), Q5 (full brief, 15 calls), Q6 (`Card(max_batches=1)`).
- Ran both with `jupyter nbconvert --execute` (2.3 on GPUs, 2.4 at the same time since it needs only Token Factory). Then checked that no Endpoint was left and no Job was unfinished.

## How it works (the flow)
```
idea ──► media_agent (LLM on Token Factory)
           ├─ start_endpoint("sana") ─► our code: ns.Endpoint(h100, spot, token).create(), wait for /v1/models
           ├─ generate_image(prompt)  ─► gen.ImageGenerator → PNG in out/
           └─ stop_endpoint("sana")   ─► and `finally: stop_endpoints()` in case the agent forgets/crashes
idea ──► job_agent ─ generate_keyframe_options([≤4 prompts]) ─► ns.Job runs job_gen.py: load Sana once,
                                                                 N images → bucket → aws s3 cp → out/jobs/
brief ─► media_agent(deps=Card) ─ options → review_image (judge agent → Review) → gate() → generate_video
```

## Results in one line each
- Q1: the agent did exactly 3 tool calls (start, generate, stop). The Endpoint was ~200 s to RUNNING plus the model load, for one image ≈ $0.18.
- Q2/Q3: asked for 6, refused, it sent 4, one Job, 4 images. 211 s of H100 → **$0.03/image**. The Job's model load (51 s) and startup dwarf the 7.5 s of generation, so more images per Job is almost free.
- Q4: with a shorter brief the judge **passed the image with a signature**, because a judge only checks what the brief says.
- Q5: 15/15 consistent with the full brief (on these 3 easy cases).
- Q6: one batch, 2 RETRY reviews, the tools refused a second batch, no video. The agent explained why and pointed out that the signature image was "nearly perfect".

## What we learned
- Endpoint for one image is wasteful: ~5 min of H100 for a 1-second job. A Job amortises the startup over many images and stops by itself.
- Guardrails belong in code (`ModelRetry`, `gate`, limits, `finally` cleanup). The prompt is only a hint.
- A judge is only as good as its brief, and it should be tested on labelled cases (with an eye on false acceptances) before it controls spend.
- For the capstone/HW3: put many Bicky postcards in one Job, add a judge with a precise brief, and gate the expensive video/audio steps on a PASS.
