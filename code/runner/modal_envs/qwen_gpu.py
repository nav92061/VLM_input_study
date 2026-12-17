"""Qwen3-VL-8B-Instruct (Apache-2.0, ungated) for the CT image-metadata conflict study.
Weights are downloaded at IMAGE BUILD time, so job containers run offline (HF_HUB_OFFLINE=1)."""
import modal

META = {
    "packages": ["torch", "transformers", "accelerate", "pillow"],
    "gpu_default": "A10G",
    "needs_secrets": [],
    "egress_domains": [],
}

REPO = "Qwen/Qwen3-VL-8B-Instruct"


def _download():
    from huggingface_hub import snapshot_download
    p = snapshot_download(REPO, cache_dir="/opt/hf/hub",
                          allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja", "merges.txt", "vocab.json"])
    print(REPO, p, flush=True)


def build(*, secrets=None):
    img = (
        modal.Image.debian_slim(python_version="3.11")
        .pip_install("torch==2.7.1", "torchvision==0.22.1", "transformers>=4.57,<5", "accelerate>=1.3", "pillow",
                     "huggingface_hub>=0.30", "safetensors", "numpy<2.4")
        .run_function(_download, timeout=1800)
        .env({"HF_HOME": "/opt/hf", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
    )
    return img, {}, {"HF_HOME": "/opt/hf", "HF_HUB_OFFLINE": "1"}
