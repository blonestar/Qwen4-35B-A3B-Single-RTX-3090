# Benchmark results

Generated from local raw benchmark logs (harness and raw logs not published). RTX 3090 24 GiB, Ryzen 7 5700X, 32 GiB RAM, llama.cpp b12969, Qwen4-35B-A3B UD-Q4_K_XL (labels with `iq4xs`: UD-IQ4_XS).
Decode = 768-token generation on an empty context (3 runs; first run can be cold); series s5–s8 add 2 code runs (1500-token HTML game). Labels with `q4kv` use a q4_0 KV cache. Retrieval = synthetic records with 3 codes at 10/50/90% depth.
Basic checks: Serbian answer, JSON mode, binary-search code (executed), forced tool call, plus one image question in configs with vision. Arithmetic is listed separately: the model answers correctly but adds an explanation, failing a strict "integer only" format check.

| Configuration | Decode tok/s (runs) | Basic checks | Strict arithmetic | Retrieval (tokens: pass, prefill tok/s, decode@full tok/s) | Vision suite | Peak VRAM MiB |
|---|---|---|---|---|---|---|
| base-16k-c13 | 86.3 / 96.6 / 97.2 | 4/4 | 0/1 | 7817: ✅, 1089, 59.9 | — | 16628 |
| mtp3-16k-c13 | 78.0 / 81.8 / 80.8 | 4/4 | 0/1 | — | — | 16986 |
| mtp5-16k-c13 | 78.0 / 82.6 / 82.5 | 4/4 | 0/1 | — | — | 17006 |
| mtp3-p0-16k | 85.8 / 91.8 / 93.0 | 4/4 | 0/1 | — | — | 17002 |
| threads4-16k | 88.7 / 96.3 / 96.6 | 4/4 | 0/1 | — | — | 16602 |
| threads12-16k | 84.8 / 96.2 / 96.6 | 4/4 | 0/1 | — | — | 16594 |
| cache15-16k | 98.9 / 104.7 / 105.1 | 4/4 | 0/1 | — | — | 18590 |
| cache10-16k | 75.1 / 79.5 / 79.4 | 4/4 | 0/1 | — | — | 13598 |
| batch2048-16k | 90.5 / 96.3 / 96.5 | 4/4 | 0/1 | — | — | 16920 |
| cache17-16k | 46.0 / 111.5 / 112.1 | 4/4 | 0/1 | — | — | 20600 |
| cache19-16k | 104.3 / 112.9 / 112.8 | 4/4 | 0/1 | — | — | 22590 |
| allgpu-16k | 122.1 / 124.1 / 124.3 | 4/4 | 0/1 | — | — | 23788 |
| cpu-share25-16k | 84.8 / 91.5 / 88.8 | 4/4 | 0/1 | — | — | 16616 |
| q8kv-cache19-16k | 102.0 / 111.8 / 111.4 | 4/4 | 0/1 | — | — | 22422 |
| resident-allgpu-16k | 124.6 / 124.6 / 124.5 | 4/4 | 0/1 | — | — | 23788 |
| resident-mtp3-cpu6-16k | 100.8 / 101.4 / 101.9 | 4/4 | 0/1 | — | — | 21952 |
| resident-mtp3-cpu8cache1-16k | 122.7 / 123.8 / 124.0 | 4/4 | 0/1 | — | — | 22048 |
| ctx64k-c17 | — | 2/2 | 0/1 | 59574: ✅, 1104, 74.9 | — | 21932 |
| ctx128k-c15 | — | 2/2 | 0/1 | 119574: ✅, 1074, 72.7 | — | 21548 |
| ctx256k-c13 | — | 2/2 | 0/1 | 239574: ✅, 983, 60.2 | — | 22960 |
| ctx512k-c7 | — | 2/2 | 0/1 | 489574: ✅, 563, 38.9 | — | 23814 |
| vision32k-c17 | 101.1 / 107.9 / 110.5 | 5/5 | 0/1 | — | — | 21144 |
| s2-vision-gpuproj-mtp3-cpu8c1-32k | 122.8 / 124.0 / 124.3 | 5/5 | 0/1 | — | 5/5 | 23808 |
| s2-vision-cpuproj-mtp3-cpu8c1-32k | 122.8 / 123.6 / 123.6 | 5/5 | 0/1 | — | 5/5 | 22664 |
| s2-mtp3-cpu12c1-128k | 91.9 / 94.1 / 93.9 | 4/4 | 0/1 | 119574: ✅, 1694, 74.2 | — | 23632 |
| s2-ctx1m-q8-c2-ub256 | — | 2/2 | 0/1 | 979574: ✅, 245, 8.3 | — | 21688 |
| s3-daily-vision-mtp3-cpu10c1-q8-64k | 96.7 / 97.3 / 97.2 | 5/5 | 0/1 | 59574: ✅, 1867, 78.6 | 5/5 | 23086 |
| s4-256k-q8-cmoe-c15-vision | 95.3 / 104.4 / 105.5 | 5/5 | 0/1 | 239574: ✅, 1065, 38.1 | 5/5 | 23710 |
| s4-256k-q8-mtp3-cpu16c1-vision | 67.2 | 2/4 (9 errors) | 0/1 | — | 0/5 | 24118 |
| s5-agent64k-mtp3 | 97.0 / 97.6 / 97.4 / 111.9 / 112.4 | 4/4 | 0/1 | — | — | 21888 |
| s5-agent64k-mtp2 | 112.3 / 112.9 / 113.4 / 125.2 / 125.7 | 4/4 | 0/1 | — | — | 21874 |
| s6-q4kxl-agent64k-mtp2-cpu10-vision | 111.8 / 113.8 / 113.8 / 125.7 / 126.4 | 5/5 | 0/1 | 59574: ✅, 1887, 89.6 | 5/5 | 23088 |
| s6-iq4xs-agent64k-mtp2-cpu10-vision | 127.8 / 129.1 / 129.6 / 134.9 / 135.5 | 5/5 | 0/1 | 59574: ✅, 2011, 99.4 | 5/5 | 19420 |
| s6-iq4xs-agent64k-mtp2-cpu4-vision | 181.1 / 181.5 / 181.4 / 190.2 / 191.4 | 5/5 | 0/1 | 59574: ✅, 2841, 132.1 | 5/5 | 21916 |
| s6-iq4xs-agent64k-mtp2-allgpu-vision | 189.2 / 189.0 / 188.9 / 199.4 / 198.8 | 5/5 | 0/1 | 59574: ✅, 3396, 132.3 | 5/5 | 22474 |
| s7-iq4xs-128k-mtp2-allgpu-vision | 187.9 / 188.6 / 188.8 / 198.9 / 198.5 | 5/5 | 0/1 | 127574: ✅, 3185, 102.8 | 5/5 | 23860 |
| s7-iq4xs-128k-mtp2-cpu4-vision | 131.7 / 132.9 / 131.3 / 143.3 / 144.5 | 5/5 | 0/1 | 127574: ✅, 2324, 81.7 | 5/5 | 22298 |
| s7-iq4xs-256k-mtp2-cpu6-vision | — | 0/4 (15 errors) | 0/1 | — | 0/5 | 24118 |
| s7-iq4xs-256k-mtp2-cpu10-vision | 95.1 / 98.3 / 98.3 / 105.9 / 105.6 | 5/5 | 0/1 | 249574: ✅, 1622, 50.3 | 5/5 | 22648 |
| s8-iq4xs-256k-q4kv-mtp2-cpu4-vision | 134.4 / 134.2 / 133.8 / 145.2 / 144.7 | 5/5 | 1/1 | 249574: ✅, 2123, 61.0 | 5/5 | 23520 |
| s8-iq4xs-192k-q4kv-mtp2-allgpu-vision | 183.9 / 185.3 / 185.1 / 198.5 / 198.1 | 5/5 | 0/1 | 189573: ✅, 3002, 90.0 | 5/5 | 24050 |
| s9-iq4xs-128k-q4kv-mtp2-allgpu-vision | 187.0 / 186.5 / 186.7 / 199.8 / 199.6 | 5/5 | 0/1 | 127574: ✅, 3226, 105.1 | 5/5 | 23064 |

## Startup failures

- `allgpu-mtp3-16k`: startup failed or timed out
- `ctx1m-q8-c6`: startup failed or timed out
- `s8-iq4xs-256k-q4kv-mtp2-allgpu-vision`: startup failed or timed out
