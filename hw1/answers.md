# Homework 1: GPU Media Worker, answers

Run: `hw1/runs/20261128T203629Z/` · date: `2026-11-28` · region: `eu-north1` · `gpu-l40s-a`, `1gpu-8vcpu-32gb`, preemptible
Price: L40S preemptible `$0.7492/h` for the whole preset ($0.65 GPU + 8 × $0.006 vCPU + 32 × $0.0016 GiB RAM; the same platform lesson 05 prices at $1.5484/h on-demand). Source: https://docs.nebius.com/compute/resources/pricing, read 2026-11-28

| | value |
|---|---|
| startup_s (Create → container start, image pull included) | 136 |
| ready_wait_s (RUNNING → model ready; server logged `ready in 48.0s`) | 55 |
| median t_gen (s), 10 assets, client HTTP timer | 2.165 |
| c = rate × t_gen (USD/asset) | 0.000451 |
| F = rate × (startup + ready) (USD/run) | 0.039749 |
| cost/asset F/N + c at N = 1 / 10 / 100 / 1000 | 0.0402 / 0.00443 / 0.000848 / 0.000490 |
| actual billable (Create → Stop 20:38:15Z), incl. 120 s idle | 337 s / $0.0701 |

**Q1 Idea.** Fox's Gift Delivery: a small red fox in round spectacles and a green scarf brings a different wished-for toy to a snowy cottage, in ten storybook scenes. I picked it because it becomes a personalised holiday card for any child (swap in their wishlist item), which is exactly what Homework 3 and my capstone scale to 200 kids.

**Q2 Model.** Sana 1.6B (`Efficient-Large-Model/Sana_1600M_1024px_diffusers`), 1024×1024, 20 steps, guidance 4.5, seed 7

**Q3 Modality.** Image

**Q4 How.** Endpoint (Serverless AI Cookbook Sana template), called from my laptop

**Q5 GPU.** L40S (preemptible)

**Q6 Median generation time (s).** 2.17 (first call 5.98 s warm-up, then 2.07–2.23 s)

**Q7 Projected cost per asset at N = 1000 (USD).** 0.00049

## Notes
- Startup and ready times come from `nebius ai logs --timestamps`, because the script started after the model had already loaded. The script's own readiness wait (0.13 s) is kept under `client_measured` in `metrics.json`.
- The Endpoint sat idle 40 s before the script started and 80 s after it finished. That idle time is in the actual bill, but not in F (lesson 05 convention: idle_s = 0).
- Compared with lesson 05 (L40S on-demand, 4.42 s/image, F = $0.114): preemptible halves the rate, and this run's startup was faster (136 s vs 225 s).
