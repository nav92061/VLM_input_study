"""MedGemma 1.5 4B (and MedGemma 1 4B if the account has access) for the CT evidence-integrity study.
Gated Hugging Face weights are downloaded at IMAGE BUILD time with the user's HF token (build secret),
so job containers never hold the token and run with HF_HUB_OFFLINE=1."""
import modal

META = {
    "packages": ["torch", "transformers", "accelerate", "pillow"],
    "gpu_default": "A10G",
    "needs_secrets": ["HUGGINGFACE"],
    "egress_domains": [],
}

def _download():
    import os, json
    from huggingface_hub import snapshot_download
    got = {}
    for repo in ["google/medgemma-1.5-4b-it", "google/medgemma-4b-it"]:
        try:
            got[repo] = snapshot_download(repo, token=os.environ["HF_TOKEN"], cache_dir="/opt/hf/hub",
                                          allow_patterns=["*.json", "*.safetensors", "*.model", "*.txt", "*.jinja"])
        except Exception as e:
            got[repo] = "UNAVAILABLE: " + type(e).__name__ + ": " + str(e)[:200]
        print(repo, got[repo], flush=True)
    if got["google/medgemma-1.5-4b-it"].startswith("UNAVAILABLE"):
        raise SystemExit("MedGemma 1.5 download failed: " + got["google/medgemma-1.5-4b-it"])
    json.dump(got, open("/opt/hf/models.json", "w"))


def build(*, secrets=None):
    secrets = secrets or {}
    tok = secrets.get("HUGGINGFACE") or secrets.get("HF_TOKEN") or ""
    if isinstance(tok, dict):
        tok = tok.get("value") or tok.get("token") or ""
    img = (
        modal.Image.debian_slim(python_version="3.11")
        .pip_install("torch==2.7.1", "transformers>=4.53,<5", "accelerate>=1.3", "pillow",
                     "huggingface_hub>=0.30", "safetensors", "sentencepiece", "numpy<2.4")
        .run_function(_download, secrets=[modal.Secret.from_dict({"HF_TOKEN": tok.strip()})], timeout=1800)
        .env({"HF_HOME": "/opt/hf", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
    )
    return img, {}, {"HF_HOME": "/opt/hf", "HF_HUB_OFFLINE": "1"}


def _shq(s):
    return "'" + s.replace("'", "'\"'\"'") + "'"
