#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check or download the exact Qwen4-35B-A3B GGUF files this recipe was tested with (SHA256-verified).

  python3 download.py DIR              show sizes and free space only
  python3 download.py DIR --download   download into DIR (files already present and correct are skipped)
  --quant UD-IQ4_XS (default, profile agent) | UD-Q4_K_XL (profiles long, max) | all
"""
import argparse, hashlib, json, os, shutil, sys, urllib.error, urllib.request
from pathlib import Path

REPO = 'unsloth/Qwen4-35B-A3B-GGUF'
REV = '85a51187d937d87d799be9a10fa30732ee31432c'
# Files the recipe was benchmarked with. Downloads must match exactly, whatever the upstream manifest says.
EXPECTED = {
    'UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf': (20516282464, '513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c'),
    'UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf': (11520258240, '419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4'),
    'UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf': (24719106144, 'c70ce391c1a6bb464837e52c5c5648292cb48b7ab38fb01b2238ed0676b97cb8'),
    'UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf': (11520258240, '419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4'),
    'mmproj-BF16.gguf': (902822144, 'db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e'),
}
MARGIN = 5 * 1024**3

def manifest(rev):
    with urllib.request.urlopen(f'https://huggingface.co/api/models/{REPO}/revision/{rev}?blobs=true', timeout=30) as r:
        return json.load(r)

def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 24), b''):
            h.update(block)
    return h.hexdigest()

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('directory', type=Path)
p.add_argument('--download', action='store_true')
p.add_argument('--quant', choices=['UD-IQ4_XS', 'UD-Q4_K_XL', 'all'], default='UD-IQ4_XS')
a = p.parse_args()
WANTED = {n: v for n, v in EXPECTED.items() if '/' not in n or a.quant in ('all', n.split('/')[0])}

rev = REV
try:
    data = manifest(rev)
except urllib.error.HTTPError as e:
    if e.code != 404:
        sys.exit(f'Hugging Face API error: {e}')
    # Upstream history can be rewritten; the files are still verified against EXPECTED below.
    print(f'WARNING: revision {REV} no longer exists upstream; trying main (files are still SHA256-checked).', file=sys.stderr)
    rev = 'main'
    data = manifest(rev)
except urllib.error.URLError as e:
    sys.exit(f'Cannot reach huggingface.co: {e.reason}')
rev = data.get('sha', rev)
files = [f for f in data['siblings'] if f['rfilename'] in WANTED]
if sorted(f['rfilename'] for f in files) != sorted(WANTED) or any(
        (f['size'], f.get('lfs', {}).get('sha256')) != EXPECTED[f['rfilename']] for f in files):
    sys.exit('Upstream files differ from the tested ones; this recipe has not been tested with them.')

base = a.directory.expanduser().resolve()
ancestor = base
while not ancestor.exists():
    ancestor = ancestor.parent
# The second shard is identical in both quants; with --quant all it is stored once (hard link).
need = sum(size for size, _ in {v[1]: v for v in WANTED.values()}.values())
free = shutil.disk_usage(ancestor).free
print(json.dumps({'repo': REPO, 'revision': rev, 'quant': a.quant, 'directory': str(base), 'download_gb': round(need / 1e9, 1),
                  'needs_free_gb': round((need + MARGIN) / 1e9, 1), 'free_gb': round(free / 1e9, 1)}, indent=2))
if not a.download:
    sys.exit(0)

verified = {}  # sha256 -> path of a file already checked in this run
for name, (size, expected) in WANTED.items():
    target = base / name
    if target.exists() and target.stat().st_size == size:
        print('Checking existing', name, flush=True)
        if sha256(target) == expected:
            print('OK, skipping', name, flush=True)
            verified[expected] = target
            continue
    if expected not in verified:  # same file from the other quant, downloaded in an earlier run?
        for other, (osize, osha) in EXPECTED.items():
            src = base / other
            if other != name and osha == expected and src.exists() and src.stat().st_size == size:
                print('Checking existing', other, flush=True)
                if sha256(src) == expected:
                    verified[expected] = src
                    break
    if expected in verified:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.unlink(missing_ok=True)
        try:
            os.link(verified[expected], target)
            print('OK (same file as', verified[expected].relative_to(base), end=')\n', flush=True)
            continue
        except OSError:
            print('Hard link not possible here; downloading a second copy.', flush=True)
    if shutil.disk_usage(ancestor).free < size + MARGIN:
        sys.exit(f'Not enough free disk space for {name}. Choose another disk.')
    target.parent.mkdir(parents=True, exist_ok=True)
    ancestor = target.parent
    temp = target.with_name(target.name + '.part')
    print(f'Downloading {name} ({size / 1e9:.1f} GB)', flush=True)
    h, done, next_report = hashlib.sha256(), 0, 1e9
    with urllib.request.urlopen(f'https://huggingface.co/{REPO}/resolve/{rev}/{name}', timeout=120) as src, temp.open('wb') as dst:
        for block in iter(lambda: src.read(1 << 20), b''):
            dst.write(block); h.update(block); done += len(block)
            if done >= next_report:
                print(f'  {done / 1e9:.1f} / {size / 1e9:.1f} GB', flush=True); next_report += 1e9
    if done != size or h.hexdigest() != expected:
        temp.unlink(missing_ok=True)
        sys.exit(f'Download of {name} incomplete or corrupted; run the command again.')
    temp.replace(target)
    verified[expected] = target
    print('OK', name, flush=True)
(base / 'manifest.json').write_text(json.dumps({'repo': REPO, 'revision': rev, 'files': files}, indent=2) + '\n')
print('All files present and verified.')
