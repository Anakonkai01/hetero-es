from huggingface_hub import hf_hub_download, snapshot_download
for line in open("models-v2.txt"):
    repo, rev = line.split()
    p = snapshot_download(repo, revision=rev, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "merges.txt", "vocab.*"])
    print(repo, p, flush=True)
print(hf_hub_download("facebook/opt-125m", "pytorch_model.bin", revision="27dcfa74d334bc871f3234de431e71c6eeba5dd6"))
