# Qwen4-35B-A3B-Single-RTX-3090

**Qwen4-35B-A3B on a single RTX 3090 (24 GB).**

Run Qwen4-35B-A3B (Unsloth GGUF) locally with llama.cpp on one 24 GB NVIDIA GPU: ~187 tok/s with 128K context and vision, 256K context at ~100 tok/s, or 1M context if you can wait.

Tested on: RTX 3090 24 GB, Ryzen 7 5700X, 32 GB RAM, Fedora 43, NVIDIA driver 580, llama.cpp **b12969** (official Linux x64 CUDA 12.8 build). Linux x64 only (on Windows, use WSL2). Other 24 GB cards and systems should work but are untested.

## Results

| Profile | Quant | Context | Speed (short prompts) | Full-context test | Vision | Peak VRAM |
|---|---|---|---|---|---|---|
| `agent` (default) | UD-IQ4_XS | 128K | ~187 tok/s (code ~200) | 128K tokens ✅, prefill ~40 s, 105 tok/s at full context | ✅ 5/5 | 23.1 GB |
| `agent192` | UD-IQ4_XS | 192K | ~185 tok/s (code ~198) | 190K tokens ✅, prefill ~63 s, 90 tok/s at full context | ✅ 5/5 | 24.05 GB (no desktop) |
| `long` | UD-Q4_K_XL | 256K | ~100 tok/s* | 240K tokens ✅, prefill ~4 min, 38 tok/s at full context | ✅ 5/5 | 23.7 GB |
| `max` | UD-Q4_K_XL | 1M | — | 980K tokens ✅, prefill ~67 min, 8 tok/s at full context | — | 21.7 GB |

- Full-context test: 3 secret codes hidden at 10/50/90% depth in synthetic text; the model must return all three. This proves that the model attends to the whole context, not real long-document reasoning.
- Vision test: invoice → JSON, counting shapes, reading a bar chart, Serbian text with diacritics, a tiny serial number in a 1280×960 image. ~1–2 s per image.
- Also checked: Serbian answers, JSON mode, working Python code, tool calls.
- \* Tested with a 15 GB expert cache; the shipped profile uses 14 GB for a bit more VRAM headroom.
- All raw numbers, including failed configurations: [results/RESULTS.md](results/RESULTS.md).

**Why it fits:** the model is a Mixture-of-Experts (35B total, ~3B active per token). In `agent`, the slightly smaller UD-IQ4_XS quant fits entirely on the GPU (only the large per-layer token embedding table stays in RAM), MTP speculative decoding drafts 2 tokens ahead, and a q4_0 KV cache keeps long context small. In `long` and `max`, the experts live in system RAM and a GPU expert cache (`--moe-cache-mib`) keeps the hot ones on the GPU, so the VRAM goes to context.

**Which quant?** UD-IQ4_XS is a bit less precise than UD-Q4_K_XL. It passed the same tests here (basic checks, vision, retrieval), but those tests are simple. If answer quality matters more than speed, use `long`.

## Requirements

- NVIDIA GPU with 24 GB VRAM and no other model loaded (`start.sh` checks free VRAM before starting)
- 32 GB system RAM
- Free disk while downloading: ~38 GB for `agent` (33 GB model), ~43 GB for `long`/`max` (37 GB), ~63 GB for both quants (58 GB), each including a 5 GB margin; an SSD helps a lot with load time
- llama.cpp **b12969 or newer** with `--moe-cache-mib` and MTP support
- Python 3.8+ (standard library only)

## Quick start

```bash
git clone https://github.com/blonestar/Qwen4-35B-A3B-Single-RTX-3090 && cd Qwen4-35B-A3B-Single-RTX-3090

# 1. llama.cpp b12969 from https://github.com/ggml-org/llama.cpp/releases/tag/b12969
#    Linux: llama-b12969-bin-ubuntu-cuda-12.8-x64.tar.gz + cudart-llama-b12969-bin-ubuntu-cuda-12.8-x64.tar.gz

# 2. Model (exact tested files, SHA256-verified; re-running skips finished files)
#    Default is UD-IQ4_XS (profile agent, 33 GB). Add --quant UD-Q4_K_XL for long/max, or --quant all
#    for both (also later: finished files are skipped, the shared shard is linked, not downloaded again).
python3 download.py /path/to/models/qwen4              # check size and free space
python3 download.py /path/to/models/qwen4 --download   # download

# 3. Settings
cp .env.sample .env    # set LLAMA_SERVER, MODEL_DIR, CUDA_LIB_DIR, PROFILE

# 4. Run
./start.sh             # prints the full command
./start.sh --run       # starts the server on http://127.0.0.1:18030 (OpenAI-compatible /v1); Ctrl-C stops it

# 5. Test
curl http://127.0.0.1:18030/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"qwen4-35b-a3b","messages":[{"role":"user","content":"Hello!"}]}'
```

Any OpenAI-compatible client works: base URL `http://127.0.0.1:18030/v1`, model `qwen4-35b-a3b`, any API key. The server listens only on localhost; to use it from another computer (or connect a client there), tunnel it (`ssh -N -L 18030:127.0.0.1:18030 user@host`) instead of exposing the port.

## Setup with an AI coding agent

Paste this into your coding agent (Claude Code, Codex, opencode, …) on the target machine:

```text
Set up Qwen4-35B-A3B locally using the recipe at https://github.com/blonestar/Qwen4-35B-A3B-Single-RTX-3090. Follow its README exactly.
Ask me before installing system packages, stopping any running program, or using more than 45 GB of disk.

1. Check the hardware: `nvidia-smi` (needs an NVIDIA GPU with 24 GB VRAM), `free -g` (32 GB RAM),
   and free disk space. Pick a disk with at least 38 GB free for the model. Report what you found.
2. Clone the repo. Download the official llama.cpp release b12969 for this OS from
   https://github.com/ggml-org/llama.cpp/releases/tag/b12969 (on Linux: llama-b12969-bin-ubuntu-cuda-12.8-x64.tar.gz
   and cudart-llama-b12969-bin-ubuntu-cuda-12.8-x64.tar.gz). Verify each archive's SHA256 against the digest shown on the
   GitHub release. Unpack both outside the repo.
3. Run `python3 download.py <model-dir>` and show me the size and free space, then run it with
   `--download`. It verifies SHA256 itself and prints progress; if it stops, run it again.
4. Copy .env.sample to .env and set LLAMA_SERVER, MODEL_DIR, CUDA_LIB_DIR (the cudart folder) and
   PROFILE=agent. Run `./start.sh` and show me the command.
5. If another program uses the GPU (check `nvidia-smi`), tell me and wait. Then run `./start.sh --run`
   in the background, wait for http://127.0.0.1:18030/health to return ok (first start can take minutes),
   and send one test chat request. Report the answer and the tokens/second from the response timings.
6. Do not expose the server outside localhost and do not change any other configuration.
```

## Connect a coding agent

The client must know the server's real context size, otherwise long sessions get cut off. Paste this into a coding agent on the machine where the client runs:

```text
Connect my coding client (DeepSeek Harness, opencode or another OpenAI-compatible client) to my
local llama.cpp server: base URL http://127.0.0.1:18030/v1, model qwen4-35b-a3b, any API key.

1. Back up the client's config file and show me its path. Change only this one model entry.
2. GET http://127.0.0.1:18030/props and read default_generation_settings.n_ctx and modalities.vision.
3. Set: context window = n_ctx; max output tokens = 8192 (16384 if n_ctx is above 65536);
   image input only if vision is true; max-tokens field "max_tokens"; developer role off;
   automatic compaction on, if the client has it.
   DeepSeek Harness names: api "openai-completions", contextWindow, maxTokens, input,
   compat.supportsDeveloperRole false, compat.maxTokensField "max_tokens".
4. Send one short message through the client and show me the answer.
```

## Profiles

Set `PROFILE` in `.env`:

- `agent`: 128K context, vision, ~187 tok/s. UD-IQ4_XS fully on the GPU, MTP speculative decoding (2 draft tokens), q4_0 KV cache. Fastest; good for coding agents and chat. Leaves ~1.5 GB VRAM free, enough for a desktop on the same GPU.
- `agent192`: the same with 192K context. Leaves only ~0.5 GB free: use it only if nothing else (not even the desktop) runs on the GPU.
- `long`: 256K context, vision, ~100 tok/s. UD-Q4_K_XL, all experts in RAM plus a 14 GB GPU expert cache, q8 KV cache. For long documents and slightly higher precision.
- `max`: 1M context, no vision, UD-Q4_K_XL. It works, but a full 1M prompt takes about an hour to read and generates ~8 tok/s.

Optional overrides: `REASONING_BUDGET` (thinking tokens per answer, default 2048, `0` = off), `CTX` (smaller context only; larger values are not checked against VRAM), `LLAMA_PORT`, `LLAMA_HOST`, `THREADS` (physical CPU cores, default 8). Single GPU only; on multi-GPU machines set `CUDA_VISIBLE_DEVICES`.

## Known limits

- The first answers after start are slower while the expert cache warms up and the model file is read from disk.
- A configuration can start fine and still run out of VRAM later (seen with 256K + MTP + 16 CPU layers). Keep some VRAM headroom.
- The q4_0 KV cache in `agent`/`agent192` passed the same tests (retrieval at full context, vision, basic checks), but those tests are simple. For the most precise long-context work use `long`.
- q8 KV saves memory but slows generation when the context is really full (at 256K: roughly 38 tok/s, vs ~60 with f16 KV in an earlier test).
- Thinking is capped at 2048 tokens per answer (`REASONING_BUDGET`). Without a cap, coding agents that enable thinking got single steps of 15–26K tokens (several minutes each). Benchmarks above were run with thinking off; automatic tool choice was not benchmarked.

## Sources

- Model: https://huggingface.co/Qwen/Qwen4-35B-A3B
- GGUF: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF (revision `85a51187d937d87d799be9a10fa30732ee31432c`)
- Runtime: https://github.com/ggml-org/llama.cpp (b12969, commit `74e7f4465`)

## License

The recipe (scripts and docs) is licensed under [AGPL-3.0-or-later](LICENSE). The license does not cover llama.cpp (MIT), the Qwen4 model weights or the Unsloth GGUF files; each has its own terms.
