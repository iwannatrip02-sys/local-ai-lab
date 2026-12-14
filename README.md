# Nauta IA · local AI lab

I research AI agent harnesses and run AI agents locally on modest hardware, and I publish what I actually measure.

- **Hardware:** AMD RX 5500 XT 8 GB (RDNA1, Vulkan), Ryzen 5 3600, 16 GB RAM, Windows.
- **Stack:** llama.cpp, Qwen4-35B-A3B at 2 bits, a coding-agent harness.
- **Rules:**
  - Every number comes from logs on this machine.
  - Predictions are written down before measuring, and they are kept even when they fail.
  - Each study ships its scripts and raw data.

## Studies
| # | Finding | Status |
|---|---|---|
| [01](studies/01-hybrid-checkpoints/) | Hybrid models were re-reading their system prompt in llama.cpp: 19.7 % of prompt-reading time. Fixed with `--checkpoint-min-step 4096` at the same RAM | Measured (Dec 2026) |

## Follow
X: [@i_wanna_trip](https://x.com/i_wanna_trip) (Spanish and English).

## License
Code: MIT. Text, data and figures: CC BY 4.0.

---

**En español:** investigo arneses de agentes de IA y la IA local en hardware modesto, y publico lo que mido de verdad, con datos y código.
