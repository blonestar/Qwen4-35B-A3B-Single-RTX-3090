#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Start Qwen4-35B-A3B (Unsloth GGUF) with llama.cpp on one 24 GB NVIDIA GPU (tested: RTX 3090 + 32 GB RAM, Linux x64).
# Usage: ./start.sh            print the command only
#        ./start.sh --run      start the server (stop it with Ctrl-C)
# Settings come from the environment, then .env, then the defaults below.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -f .env ]]; then
  n=0
  while IFS= read -r line || [[ -n $line ]]; do
    n=$((n + 1)); line=${line%$'\r'}
    [[ $line =~ ^[[:space:]]*(#|$) ]] && continue
    if [[ ! $line =~ ^[[:space:]]*([A-Z_][A-Z0-9_]*)[[:space:]]*=[[:space:]]*(.*)$ ]]; then
      echo "start.sh: ignoring .env line $n: $line" >&2; continue
    fi
    key=${BASH_REMATCH[1]}; value=${BASH_REMATCH[2]}
    if [[ $value =~ ^\"(.*)\"[[:space:]]*$ || $value =~ ^\'(.*)\'[[:space:]]*$ ]]; then value=${BASH_REMATCH[1]}
    else value=${value%%[[:space:]]#*}; value=${value%"${value##*[![:space:]]}"}; fi
    [[ $value == '~' || $value == '~/'* ]] && value=$HOME${value#\~}
    if [[ -z ${!key+x} ]]; then export "$key=$value"; fi
  done < .env
fi
: "${LLAMA_SERVER:?Set LLAMA_SERVER in .env (path to llama-server, llama.cpp b12969 or newer)}"
: "${MODEL_DIR:?Set MODEL_DIR in .env (folder used by download.py)}"
if [[ -n ${CUDA_LIB_DIR:-} ]]; then
  [[ -d $CUDA_LIB_DIR ]] || { echo "CUDA_LIB_DIR is not a directory: $CUDA_LIB_DIR" >&2; exit 1; }
  export LD_LIBRARY_PATH="$CUDA_LIB_DIR${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
PROFILE=${PROFILE:-agent}

mmproj=(--mmproj "$MODEL_DIR/mmproj-BF16.gguf")
mtp=(--spec-type draft-mtp --spec-draft-n-max 2 --spec-draft-n-min 0 --spec-draft-p-min 0.0 --spec-draft-p-split 0.10 --spec-draft-ngl 99)
resident_ple=(--lazy-mode off --load-mode none --override-tensor 'per_layer_token_embd.*=CPU')
case $PROFILE in
  # ~187 tok/s, 128K context, vision. Smaller UD-IQ4_XS quant, every layer on the GPU, MTP, q4_0 KV cache. Peaks at 23.1 GB VRAM. Default.
  agent)    quant=UD-IQ4_XS;  kv=q4_0; ctx=131072;  ub=512; min_free=23100; profile_args=(--moe-cache-mib 0 "${resident_ple[@]}" "${mtp[@]}" "${mmproj[@]}") ;;
  # Same as agent with 192K context. Peaks at 24.05 GB VRAM: only for a GPU with nothing else on it (no desktop).
  agent192) quant=UD-IQ4_XS;  kv=q4_0; ctx=196608;  ub=512; min_free=24000; profile_args=(--moe-cache-mib 0 "${resident_ple[@]}" "${mtp[@]}" "${mmproj[@]}") ;;
  # ~100 tok/s, 256K context, vision. Experts in RAM + 14 GB GPU expert cache.
  long)     quant=UD-Q4_K_XL; kv=q8_0; ctx=262144;  ub=512; min_free=22000; profile_args=(-cmoe --moe-cache-mib 14000 --load-mode mmap --lazy-mode on "${mmproj[@]}") ;;
  # 1M context, no vision. Very slow at full length (about 1 hour prefill, ~8 tok/s decode).
  max)      quant=UD-Q4_K_XL; kv=q8_0; ctx=1048576; ub=256; min_free=22000; profile_args=(-cmoe --moe-cache-mib 2000 --load-mode mmap --lazy-mode on) ;;
  *) echo "Unknown PROFILE=$PROFILE (use agent, agent192, long or max)" >&2; exit 2 ;;
esac
model="$MODEL_DIR/$quant/Qwen4-35B-A3B-$quant-00001-of-00002.gguf"

# THREADS: physical CPU cores to use (tested with 8 on an 8-core CPU).
# REASONING_BUDGET: max thinking tokens per answer. Agents (e.g. DeepSeek Harness) turn thinking on, and unlimited
# thinking made single agent steps run 15-26K tokens (minutes). 0 disables thinking, -1 means unlimited.
args=(-m "$model" --alias qwen4-35b-a3b -ngl 99 -c "${CTX:-$ctx}" -t "${THREADS:-8}" -np 1 -b 512 -ub "$ub"
  --flash-attn on --cache-type-k "$kv" --cache-type-v "$kv" --fit off
  "${profile_args[@]}"
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0.0 --repeat-penalty 1.0
  --reasoning-budget "${REASONING_BUDGET:-2048}" --no-context-shift --jinja
  --host "${LLAMA_HOST:-127.0.0.1}" --port "${LLAMA_PORT:-18030}")

if [[ ${1:-} != --run ]]; then
  printf '%q ' "$LLAMA_SERVER" "${args[@]}"; printf '\n'; exit 0
fi
[[ -x $LLAMA_SERVER ]] || { echo "llama-server not found: $LLAMA_SERVER" >&2; exit 1; }
[[ -f $model ]] || { echo "Model not found; run: python3 download.py \"$MODEL_DIR\" --download --quant $quant" >&2; exit 1; }
help=$("$LLAMA_SERVER" --help 2>&1 || true)
if [[ $help != *--moe-cache-mib* ]]; then
  printf '%s\n' "${help: -800}" >&2
  echo "llama-server failed to run or lacks --moe-cache-mib; use llama.cpp b12969 or newer and check CUDA_LIB_DIR." >&2; exit 1
fi
free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1 || true)
[[ $free =~ ^[0-9]+$ ]] || { echo "Cannot read free VRAM with nvidia-smi." >&2; exit 1; }
(( free >= min_free )) || { echo "Only ${free} MiB VRAM free (profile $PROFILE needs ${min_free}). Close other GPU programs/models first." >&2; exit 1; }
exec "$LLAMA_SERVER" "${args[@]}"
