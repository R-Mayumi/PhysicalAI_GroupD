import hashlib,json
from ops import ROOT,evidence
src=ROOT/'downloads/Qwen3.5-4B-Q4_K_M.gguf.part'
h=hashlib.sha256()
with src.open('rb') as f:
    while chunk:=f.read(8*1024*1024):h.update(chunk)
assert src.stat().st_size==2707513696 and h.hexdigest()=='25082a7dd3776cc3c741c6347d3bd04523f05796607b3fbc32fa3a25dfa1418c'
dst=src.with_suffix('');src.rename(dst)
(evidence('L15')/'model_verification.json').write_text(json.dumps(dict(status='PASS',path=str(dst),bytes=dst.stat().st_size,sha256=h.hexdigest(),revision='f9f88ac3e234be915e23811a6d28ea287bdb927e',url='https://huggingface.co/lmstudio-community/Qwen3.5-4B-GGUF/resolve/f9f88ac3e234be915e23811a6d28ea287bdb927e/Qwen3.5-4B-Q4_K_M.gguf?download=true'),indent=2))
print(h.hexdigest())
