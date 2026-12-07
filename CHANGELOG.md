# Changelog

## 0.2.0 – 2026-12-07
- `agent` (default) now has 128K context (was 64K) with a q4_0 KV cache: same speed (~187 tok/s), peaks at 23.1 GB VRAM.
- New `agent192` profile: 192K context, ~185 tok/s, only for a GPU with nothing else on it (24.05 GB peak).
- `start.sh`: KV cache type is set per profile.

## 0.1.3 – 2026-12-07
- README: note on the measured 128K/192K `agent` contexts. RESULTS: basic-checks description now lists the image check.

## 0.1.2 – 2026-12-07
- README: shorter coding-agent prompt (reads context size and vision support from the server; no image input for `max`); `CTX` note.

## 0.1.1 – 2026-12-07
- README: prompt for connecting a coding agent (DeepSeek Harness and other OpenAI-compatible clients) with the server's real context size and a sane max output, so long agent sessions compact instead of hitting the context limit.
- `results/RESULTS.md`: new s7/s8 rows (UD-IQ4_XS at 128K/192K/256K, q4_0 KV cache); not shipped as profiles yet.

## 0.1.0 – 2026-12-04
- First public version.
- `start.sh` with three tested profiles: `agent` (64K, vision, ~190 tok/s, UD-IQ4_XS fully on the GPU with MTP, default), `long` (256K, vision, ~100 tok/s, UD-Q4_K_XL), `max` (1M, no vision, UD-Q4_K_XL).
- Thinking capped with `--reasoning-budget` (default 2048 tokens) so coding agents don't spend minutes per step.
- `download.py --quant UD-IQ4_XS|UD-Q4_K_XL|all`: exact tested files (size + SHA256 hard-coded; the second shard is identical in both quants and is stored once via hard link), skips files already downloaded, progress output, falls back to `main` if the pinned Hugging Face revision disappears.
- README with measured results, requirements, quick start and an AI-agent setup prompt; full numbers in `results/RESULTS.md`.
