# Decision: base model, training, pair generation, export

## Pick
- **Primary: Qwen2.5-1.5B-Instruct** (Apache-2.0). Standard Qwen2 architecture, so it has
  mature support in transformers/peft and llama.cpp. Its English rewriting is good for its size,
  and it runs at about 10 tok/s on a Pi 5 at Q4_K_M.
- **Fallback (Pi-only path): Qwen2.5-0.5B-Instruct** (Apache-2.0). Same tokenizer and chat
  template, so all code is shared. Weaker at keeping meaning, but small enough to LoRA-train on the Pi.
- **Watch: Qwen3.5-0.8B / 2B** (Apache-2.0, released Mar 2026). These are newer, but they use a hybrid
  Gated-DeltaNet architecture with a vision part. They need the latest llama.cpp, and CPU training in
  transformers falls back to slow pure-torch kernels. Revisit once the pipeline works.

## Candidates
| Model | Params | License | Q4_K_M file / RAM | Pi 5 gen speed | Notes |
|---|---|---|---|---|---|
| Qwen2.5-1.5B-Instruct | 1.5B | Apache-2.0 | ~1.1 GB / ~1.5 GB | ~10 tok/s [1][2] | **primary** |
| Qwen2.5-0.5B-Instruct | 0.5B | Apache-2.0 | ~0.4 GB / ~0.7 GB | ~25-30 tok/s (est., scaled) | **fallback** |
| Qwen3-1.7B | 1.7B | Apache-2.0 | ~1.1 GB / ~1.6 GB | ~8 tok/s (Ollama) [1] | thinking-mode template adds hassle |
| Llama-3.2-1B-Instruct | 1.2B | Llama community (gated) | ~0.8 GB / ~1.2 GB | ~11 tok/s (Ollama) [1] | gated download, weaker writer |
| Gemma-3-1B-it | 1B | Gemma terms (gated) | ~0.8 GB / ~1.2 GB | ~10-15 tok/s [3] | gated download, non-OSI license |
| SmolLM2-1.7B-Instruct | 1.7B | Apache-2.0 | ~1.1 GB / ~1.6 GB | ~8-10 tok/s (est.) | rewriting noticeably weaker |
| Qwen3.5-0.8B / 2B | 0.8/2B | Apache-2.0 | 0.5 / 1.3 GB | n/a | new architecture, see above |

Speeds are generation (decode) with 4 threads. Prompt processing is several times faster.
llama.cpp runs ~10-20% faster than Ollama [3]. These numbers come from different setups. We will measure our own with llama-bench.

## Training: LoRA with transformers + peft
- Pi 5 CPU: 4x A76 cores with no bf16 matmul support, so training runs in fp32. Realistic PyTorch throughput is ~30-60 GFLOPS.
  LoRA costs about 4 x params FLOPs per token (forward + backward through activations).
- Data: 1.5k pairs x ~350 tokens (prompt + target) = ~0.5M tokens per epoch.
  - **0.5B: ~1e15 FLOPs, about 5-9 h/epoch. The model is 2 GB in fp32, so RAM is OK.** This is feasible on the Pi.
  - **1.5B: ~3e15 FLOPs, about 15-30 h/epoch. The model alone is 6 GB in fp32, so RAM is too tight with 8 GB.** Not realistic on the Pi.
  - These are estimates. A 10-step smoke run will measure the real speed.
- So the 1.5B is trained on **Kaggle (free 2x T4, 30 h/week)** or Colab: ~20-40 min for 3 epochs.
  **This uploads the training pairs (Omar's text), so it needs his explicit OK.**
  If he says no: train the 0.5B on the Pi in the background (2-3 epochs = 1-1.5 days).
- Settings: LoRA r=16, alpha=32, dropout 0.05, on all attention + MLP projections; lr 2e-4;
  max_len 512; loss on the target (Omar text) only.

## Pair generator (Omar text -> AI-style text), LOCAL
- **Qwen2.5-3B-Instruct GGUF Q4_K_M** (~2.1 GB) via llama.cpp. The license is *qwen-research*
  (non-commercial), which is fine for Omar's personal use. Expected speed is ~5 tok/s gen and ~40 tok/s prompt.
- 1.5k pairs x (~400 prompt + ~300 output tokens): ~4 h prompt + ~25 h gen = **~1-1.5 days**
  in the background. A faster alternative is the 1.5B primary model as generator (~12 h, but more
  generic AI-style text). Several style prompts plus temperature 0.7-1.0 give variety.
- Opt-in only: the Claude API would do this in minutes and better, but it sends Omar's text to a cloud
  API. We only use it if Omar OKs it.

## Inference / export
- Build llama.cpp from source with cmake (CPU, ARM NEON, dotprod are auto-detected).
- Pipeline: `convert_hf_to_gguf.py` base -> f16 GGUF. Then either merge the LoRA in peft and convert,
  or `convert_lora_to_gguf.py` + `llama-export-lora`. Then `llama-quantize` to Q4_K_M (or Q5_K_M if
  quality needs it). Final model is ~1.1 GB and runs at ~10 tok/s on the Pi, so a 200-word rewrite takes ~30 s.
- Temporary disk during export for the 1.5B is ~6 GB (merged HF + f16 GGUF). Intermediates are deleted afterwards (needs Omar).

## Eval tools
- Rule-based AI-pattern scorer (stdlib, no download).
- Stylometry: scikit-learn char 2-5-gram TF-IDF plus function-word frequencies, measured as cosine to held-out Omar text.
- Meaning preserved: sentence-transformers **all-MiniLM-L6-v2** (~90 MB, Apache-2.0), cosine of input vs output.
- Optional, secondary: AI-detector classifier (e.g. roberta-base-openai-detector, ~500 MB). Not in the first download list.

## Sources
[1] Stratosphere, LLM performance on Raspberry Pi 5:
    https://stratospherelinuxips.readthedocs.io/en/develop/immune/research_rpi_llm_performance.html
[2] Arm learning path, llama.cpp thread sweep on Pi 5 (qwen2.5-1.5b q4_0: 10.5-12.4 tok/s):
    https://learn.arm.com/learning-paths/cross-platform/llm-decode-roofline/threads-and-size/
[3] tinyweights, Run LLMs on Raspberry Pi 5: https://tinyweights.dev/posts/run-llms-raspberry-pi-5/
[4] Qwen2.5 blog (licenses: 3B = Qwen Research, others Apache-2.0): https://qwenlm.github.io/blog/qwen2.5-llm
[5] Qwen3.5 small GGUF / architecture notes: https://huggingface.co/unsloth/Qwen3.5-2B-GGUF
