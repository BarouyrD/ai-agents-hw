# Capstone Proposal: Bicky Between Two Homes

*A postcard factory starring my real cat Bicky, born in Belgium and adopted by an Armenian.*

## 1. Problem and User
- **Audience:** friends and family on both sides, Belgian and Armenian, plus anyone who likes cats and travel postcards. The same approach works for any pet owner or small brand that needs one real character to stay recognisable across hundreds of personalised assets.
- **What each run produces:** for every record, a postcard of Bicky in a Belgian, Armenian or mixed scene:
  - a still image of Bicky in the scene,
  - a spoken greeting,
  - a short music jingle in a matching style,
  - a composed postcard PNG.

  For a sampled 10 records, the still is also animated into a 5 s "living postcard" MP4, with the jingle and voice mixed in.
- **Why it matters:** the hard problem is **identity**. A text prompt can't keep a real cat looking like herself (lessons 01b and 02). This project uses Bicky's real photos as references and measures, against my own human labels, whether every asset still looks like her.

## 2. Input Records (`CSV`)
- **Source:** `capstone/data/postcards.csv`, 100 synthetic rows that I write (places and themes, no personal data). My own Bicky photos go in `capstone/reference/`.
- **Split:**
  - 40 Belgium, e.g. Grand-Place in Brussels, Bruges canals, Atomium, Ghent, the Ardennes, waffles, frites, Manneken Pis, comics murals.
  - 40 Armenia, e.g. Mount Ararat from Khor Virap, Garni temple, Geghard, Lake Sevan, Tatev, Yerevan Cascade, lavash, apricots, a duduk player's courtyard.
  - 20 mixed, e.g. waffles with Armenian apricot jam beneath Ararat, or a duduk and accordion duet on a Bruges canal.
- **Schema:** `id, theme (BE|AM|MIX), place, scene, hero_item, music_style, greeting_lang, greeting`
  - Example: `p042, AM, Garni Temple, Bicky sits on the ancient steps at sunset, a basket of apricots, Armenian folk with duduk, en, "Barev from Garni! Bicky found the sunniest step in Armenia."`
- **Batch size:** 100 records for image + speech + music. A 10-record video sample picked with `seed=42`, stratified 4 BE / 4 AM / 2 MIX.

## 3. GPU Media Models
| Role | Model | Modality | Target GPU | Licence |
|---|---|---|---|---|
| Bicky in scene | `Qwen/Qwen-Image-Edit-2511` (pin revision on first run) | Reference-image edit → 1024×1024 PNG | H100, preemptible | [Apache-2.0](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) |
| Greeting | `hexgrad/Kokoro-82M` | Text-to-speech → MP3 (English voice with Dutch or Armenian words) | L40S, preemptible | [Apache-2.0](https://huggingface.co/hexgrad/Kokoro-82M) |
| Jingle | `ACE-Step/Ace-Step1.5` | Text-to-music → 8–10 s MP3 | L40S or H100, preemptible | [MIT](https://huggingface.co/ACE-Step/Ace-Step1.5) |
| Animation | `Wan-AI/Wan2.2-I2V-A14B-Diffusers` | Image-to-video → 5 s MP4 (10 records) | H100, preemptible | [Apache-2.0](https://huggingface.co/Wan-AI/Wan2.2-I2V-A14B-Diffusers) |
| Planner / judge | OpenAI-compatible LLM + VLM (e.g. Nebius AI Studio) | Text, vision | API | per model |

Kokoro has no Dutch or Armenian voice, so every greeting is spoken in English with words from Bicky's two homes mixed in:
- Dutch on the Belgian cards ("Hallo", "Groetjes", "Gezellig", "Lekker", "Smakelijk").
- Armenian on the Armenian cards ("Barev", "Shnorhavor").
- Both on the mixed cards.

The ASR check reports how well those words come through.

## 4. Pipeline & Quality Checks
**Engine:** built on the course's MIT reference engine (`examples/mediafactory`: async tickets, resume, batch Jobs, cost accounting) with my own application profile (`application.yaml`, `prompts.yaml`, `rubric.yaml`, records). The postcard composer and the identity evaluation are my additions.

```
records.csv → Planner (LLM): copy, scene prompt, voice line, music prompt, motion prompt
            → Qwen-Image-Edit (Bicky photos + scene prompt) → Judge → retry ≤2
            → Kokoro greeting  +  ACE-Step jingle (independent of the image)
            → [10 sampled] Wan2.2 I2V on the accepted still   (async, ticketed Job)
            → Postcard composer (PNG; MP4 with audio mix)       → S3 bucket
```
- **Async:** every GPU stage runs as a batch Job: one model load, many records, a job ID and ticket persisted per item, and a killed run resumes without redoing finished items. Video is the long-running ticketed stage.
- **Acceptance criteria the judge enforces:**
  1. **Identity:** the cat is recognisably Bicky (fur colour and markings match the reference photos). Checked by a VLM against the reference and calibrated on the human-labelled golden set.
  2. **Scene and cleanliness:** the place or hero item is visible, with no readable text, watermark or extra cats. On audio, ASR (Whisper) finds the place name in the greeting, and the jingle meets its duration and loudness bounds.
- **Golden set:** about 40 generated stills that I label myself (`is_bicky`, `scene_ok`). I report judge vs human agreement (precision and recall on `is_bicky`) and use it as the quality baseline.
- **SLO per run (initial targets):**
  - success rate ≥ 90 % accepted;
  - p95 time per image asset ≤ 60 s and per video ≤ 180 s;
  - cost per accepted postcard ≤ $0.03 (image + speech + music);
  - pass/fail report and a go/no-go call.
- **Observability:** a trace per record (stage spans with GPU seconds, retries and the judge verdict) answering "why this cost / why this long", plus a run dashboard (success rate, p95, cost per accepted asset).

## 5. Initial Budget Estimate (lesson 1.5 cost model)
Rates (eu-north1, read 2026-11-28, [Nebius pricing](https://docs.nebius.com/compute/resources/pricing) and the public spot-price API): L40S preemptible **$0.7492/h**, H100 preemptible **$0.79/h** (spot, changes over time). F = rate × (startup + load), c = rate × t_gen. Times marked *est.* will be measured on the first run.

| Stage | Generations | t_gen | F per Job | Est. cost |
|---|---|---|---|---|
| Qwen-Image-Edit, H100 | 100 + 20 % retries = 120 | ~25 s *est.* | ~360 s *est.* → $0.08 | 120 × $0.0055 + $0.08 ≈ **$0.74** |
| Kokoro, L40S | 100 | 1.88 s (lesson 01) | ~190 s (HW1-like) → $0.04 | ≈ **$0.08** |
| ACE-Step, L40S | 100 | 2.88 s (lesson 01) | ~240 s *est.* → $0.05 | ≈ **$0.11** |
| Wan2.2-I2V-A14B, H100 | 10 + 2 retries | 40.7 s (lesson 01, 640×480, 20 steps) | ~600 s *est.* → $0.13 | ≈ **$0.24** |
| LLM planner + VLM judge | ~250 calls | — | — | ≈ **$0.30** *est.* |

- **Full batch:** about **$1.50** of GPU and API per run, so roughly $0.015 per postcard (with no idle time and one Job per stage).
- **With sharding into parallel Jobs (Module 3):** add F per extra Job.
- **Development allowance:** about $10–15 for test runs, golden-set generations and reruns.
