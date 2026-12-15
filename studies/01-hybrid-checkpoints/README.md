# Hybrid models were re-reading their system prompt in llama.cpp (and a one-line fix)

*Study 01 · December 2026 · [Resumen en español abajo](#resumen-en-español)*

![Share of prompt-reading time spent re-reading the system prompt](figures/G1_relectura_en.png)

## TL;DR
- **Setup:** Qwen4-35B-A3B at 2 bits (Unsloth UD-IQ2_XS) on llama.cpp build b12973 (Vulkan). Hardware: AMD RX 5500 XT 8 GB, Ryzen 5 3600, 16 GB RAM. The model drives a coding-agent harness.
- **The model is hybrid:** 30 layers carry a recurrent state (Gated DeltaNet) and 10 are attention layers. A recurrent state cannot be truncated to an earlier position, so `llama-server` keeps **context checkpoints** (63 MiB each here) to roll back to.
- **The problem:** I had lowered `--ctx-checkpoints` to 8 to save RAM, with `--checkpoint-min-step 1024`. With that combination the list fills quickly, and the server evicts the oldest checkpoint: the one at the end of the system prompt. In a deterministic test this happened when the conversation was only **12,560 tokens** long. From then on, every new conversation re-reads the ~4,400-token system prompt from token 0.
- **Measured cost:** **19.7 %** of all prompt-reading time (962 of 4,883 s) across 15 agent benchmark runs and 1 real session. Median 34 s per new conversation; 25 of 41 new conversations started from zero.
- **The fix:** `--checkpoint-min-step 4096`, still with 8 checkpoints, so RAM is unchanged. This holds on build b12973. On a newer build that includes PR #34101 (b13269), the same test needs `--ctx-checkpoints 16` instead; see [Upstream status](#upstream-status).
  - **Deterministic test, repeated twice with identical results token for token:**
    - New conversation: 43 s → **8 s**.
    - Editing an old tool result: 229 s → 180 s.
    - Editing a recent turn: unchanged.
  - **Real agent benchmark:**
    - 6 of 6 new conversations reused the system prompt (before: 15 of 40).
    - 7-11 s each (before: median 34 s).
    - Zero checkpoint evictions.

![Oldest surviving checkpoint as the conversation grows](figures/G2_punto_sistema_en.png)

## Why it happens
In our logs a new checkpoint appears roughly once per request. Per the server code before PR #34101, when the list reaches `--ctx-checkpoints` the server:
1. thins out the checkpoints closer than `--checkpoint-min-step` to the previous one (the first one is never thinned);
2. if the list is still full, erases the front of the list (`erasing old context checkpoint`). The front is the system-prompt checkpoint.

**What we measured:**
- With a spacing of 1,024, the front (at token 4,905) was erased when the conversation reached 12,560 tokens. After that, the oldest survivor kept moving up as the conversation grew (figure above): 18 erasures in E2.
- With a spacing of 4,096, the survivors are spread out and a 26K conversation fits in 8 without touching the first one: 0 erasures in E2 and in E3.
- Edits near the end still found a nearby checkpoint: same cost as with 1,024.

Upstream defaults today are 32 checkpoints with a spacing of 8,192, which probably avoids this. The problem shows up when you lower the checkpoint count to save RAM, as many people with small machines do. See [Upstream status](#upstream-status).

## The three experiments
Each one was preregistered before measuring: predictions and refutation criteria were written down first. The preregistrations and results are in [`preregistrations/`](preregistrations/), in Spanish, including what failed.

| | What | Data |
|---|---|---|
| **E1** | Where re-reading comes from, in 763 requests from real agent runs | [`data/e1_summary.json`](data/e1_summary.json) |
| **E2** | Deterministic synthetic test: spacing 1,024 / 4,096 / 8,192 / 1,024 again | [`data/e2_*.jsonl`](data/), [`data/e2_checkpoint_erasures.csv`](data/e2_checkpoint_erasures.csv) |
| **E3** | Confirmation on the real agent benchmark (3 tasks × 2 passes) with 4,096 | [`data/e3_summary.json`](data/e3_summary.json) |

![Same test, only the spacing changes](figures/G3_prueba_en.png)
![Real agent tasks](figures/G4_banco_real_en.png)

**Instrument ([`scripts/analyze_rereads.py`](scripts/analyze_rereads.py)).** It reads the server log at verbosity 3. For each request it computes:
- C: the tokens in cache;
- L = f_keep × C: the common prefix;
- the total prompt T = N − G: tokens at release minus generated tokens;
- the resume position s = T − P, where P is the number of prompt tokens processed.

The part due to the engine is L − s: the recurrent state rolled back to a checkpoint before the change. The part due to the harness starts at L.
- **Positive control:** with f_keep = 1, s must be C − 1. It holds in 696/696 requests.
- **What failed:** a first version estimated s from the progress lines and failed its positive control (21/104), because the progress has two decimals. It was replaced before interpreting anything.

## Limits
- One model, one PC, and one engine build for E1-E3 (b12973, Dec 3). The thinning code changed upstream on Dec 8 (PR #34101). A later build with that change (b13269) was measured afterwards with the E2 test only (E2b, see [Upstream status](#upstream-status)).
- E2 uses synthetic turns of ~1,000 tokens. Real agent turns are more irregular, which is why E3 exists. E3 has only 6 new conversations and 6 edits, compared against a historical (not simultaneous) baseline. The metric is mechanical (where checkpoints land), not a speed measurement.
- In daily use the saving depends on how often you start or compact conversations.
- About 64 % of what is re-read after an edit is caused by the harness itself (it masks old tool results). This setting does not fix that part.

## Upstream status
Checked on Dec 14, 2026 against master `10e2aca`. Our build b12973 is from Dec 3.

- **[PR #34101](https://github.com/ggml-org/llama.cpp/pull/34101)** (merged Dec 8) rewrote the thinning step. It now keeps "the oldest one" explicitly ([line 2730](https://github.com/ggml-org/llama.cpp/blob/10e2aca034d77cb399c71b2511996e009a68b5c8/tools/server/server-context.cpp#L2730)).
- **The cap loop right after it is unchanged.** When the list is still at `--ctx-checkpoints`, it erases `checkpoints.begin()` ([lines 2758-2765](https://github.com/ggml-org/llama.cpp/blob/10e2aca034d77cb399c71b2511996e009a68b5c8/tools/server/server-context.cpp#L2758-L2765)). The checkpoint that #34101 means to keep for the shared system prompt is therefore still erased.
  - With the defaults (32 checkpoints, spacing 8,192) this loop rarely runs. With a small count such as 8 it runs constantly.
- **[PR #34490](https://github.com/ggml-org/llama.cpp/pull/34490)** (open) fixes where the system-prompt checkpoint is created with parallel slots. It does not touch the cap loop.
- **[PR #25592](https://github.com/ggml-org/llama.cpp/pull/25592)** (open) reworks checkpoint handling for hybrid models.
- **Reported first by someone else:** on Dec 13, [@ilukinov reported the same eviction in #34490](https://github.com/ggml-org/llama.cpp/pull/34490#issuecomment-7666069981) with a patch that keeps the oldest checkpoint, measured with `-ctxcp 2`; the PR author plans it as a follow-up PR. We missed that comment when we checked for prior reports. [Our comment](https://github.com/ggml-org/llama.cpp/pull/34490#issuecomment-7720003534) adds an independent measurement with 8 checkpoints and the configuration-only workaround.
- **Measured on a newer build (E2b, Dec 14-15): the configuration fix depends on the build.** On b12973 we had predicted no change for newer builds. That prediction was wrong.
  - On b13269 (commit `467be7e23`, includes #34101), the same deterministic E2 test with 8 checkpoints and spacing 4,096 erased checkpoints 58 times. The edit of turn 4 restarted from position 0.
  - With spacing 1,024, the new conversation restarted from 0 again.
  - Only `--ctx-checkpoints 16 --checkpoint-min-step 4096` kept the system-prompt checkpoint in every phase, with 0 erasures. That costs up to 8 × 63 MiB more RAM, and only if those checkpoints are actually created.
  - E2b reuses the E2 protocol without a new preregistration. Data: [`data/e2b_*.jsonl`](data/); result: [`preregistrations/RESULTADO_E2b.md`](preregistrations/RESULTADO_E2b.md).
  - Posted as a [follow-up comment in #34490](https://github.com/ggml-org/llama.cpp/pull/34490#issuecomment-7744207279). On current code, the cap-loop change proposed by @ilukinov still looks like the real fix.

| b13269, ctx-checkpoints / min-step | Edit of turn 4 | Edit near the end | New conversation | Erasures |
|---|---|---|---|---|
| 8 / 4,096 | from 0, 218 s | 3,069 tokens, 30 s | from 4,905, 7.7 s | 58 |
| 8 / 1,024 | from 4,905, 188 s | 3,069 tokens, 29 s | **from 0, 43 s** | 7 |
| 12 / 2,048 | from 4,905, 188 s | 3,764 tokens, 34 s | from 4,905, 7.5 s | 0 |
| **16 / 4,096** | from 4,905, 176 s | 3,069 tokens, 29 s | from 4,905, 7.5 s | **0** |

## Reproduce
- `scripts/synthetic_checkpoint_test.py` is the exact E2 script; only the paths at the top were replaced.
- It needs `llama-server`, the model, a system prompt with tools (`system_and_tools.json`) and the llama.cpp `docs/*.md` as filler text.
- `scripts/presets_example.ini` is the preset used.

## How this was done
Measurements and logs come from my own PC. I work with AI coding agents (Claude Code) for analysis and scripts, and I review the results.

---

## Resumen en español
- **El problema:** con Qwen4-35B-A3B (modelo híbrido) en llama.cpp con `--ctx-checkpoints 8 --checkpoint-min-step 1024`, el servidor borra el punto de control del prompt del sistema cuando la conversación llega a ~12.500 tokens. Desde ahí, cada conversación nueva relee el prompt del sistema desde cero. Eso fue el **19,7 %** del tiempo de lectura en 15 bancos de mi agente y 1 sesión real.
- **El arreglo:** `--checkpoint-min-step 4096` con los mismos 8 puntos, así que la RAM no cambia. Vale para la versión b12973. En una versión más nueva con el PR #34101 (b13269) hacen falta 16 puntos de control (E2b, en «Upstream status»).
  - Prueba determinista: conversación nueva de 43 a 8 s; editar un resultado viejo, de 229 a 180 s; editar algo reciente, igual.
  - Banco real: 6 de 6 conversaciones nuevas reusan el prompt del sistema, frente a 15 de 40 antes; tardan 7-11 s, frente a una mediana de 34 s.
- **Método:** tres experimentos con prerregistro. Los documentos originales, con lo que falló, están en `preregistrations/`.
