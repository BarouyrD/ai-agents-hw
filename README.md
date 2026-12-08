# Production AI Agents for Media Generation — my work

Homework and capstone for the DataTalksClub × Nebius course
(course material: `~/projects/production-ai-agents-for-media-generation`).

| Folder | What |
|---|---|
| `hw1/` | Homework 1: GPU Media Worker. 10 Sana images in one Endpoint run, plus the cost per asset ([notes](hw1/NOTES.md)) |
| `hw2/` | Homework 2: Media Agent. An agent that starts/stops its own GPUs (Endpoint, Job) and a judge that gates the video ([answers](hw2/answers.md), [notes](hw2/NOTES.md)) |
| `capstone/` | Capstone: "Bicky Between Two Homes", a Belgian/Armenian postcard factory starring my cat ([proposal](capstone/proposal.md)) |

`hw1/`: Python 3.12, standard library only: `python3 hw1/run.py --help`.
`hw2/`: its own uv project: `cd hw2 && uv sync && uv run jupyter lab` (needs `NEBIUS_API_KEY` and `BUCKET` in the repo-root env file).
