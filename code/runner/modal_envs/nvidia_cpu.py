"""CPU-only env for running NVIDIA-hosted VLM API calls from Modal (protocol D1 runner).
The NVIDIA API key comes from the user's stored credential via build secrets and is set as an
environment variable in the image; it never appears in job inputs, logs or outputs."""
import modal

META = {"packages": ["requests"], "gpu_default": None, "egress_domains": ["integrate.api.nvidia.com"],
        "needs_secrets": ["LLAMA3211BVISIONINSTRUCT"]}


def build(*, secrets=None):
    secrets = secrets or {}
    k = secrets.get("LLAMA3211BVISIONINSTRUCT") or ""
    if isinstance(k, dict):
        k = k.get("value") or k.get("token") or ""
    k = k.strip()
    if not k:
        raise SystemExit("NVIDIA key credential missing")
    img = (modal.Image.debian_slim(python_version="3.11")
           .pip_install("requests")
           .env({"NVIDIA_API_KEY": k}))
    return img, {}, {}
