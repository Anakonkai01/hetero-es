set -euo pipefail
D=$HOME/vllm-probe-20261209
cd $D
export UV_CACHE_DIR=$D/uv-cache UV_PYTHON_INSTALL_DIR=$D/python PIP_NO_CACHE_DIR=1
python3 -m venv bootstrap
bootstrap/bin/pip install --no-cache-dir -q uv
bootstrap/bin/uv venv -q --python 3.12 venv
bootstrap/bin/uv pip install -q --python venv/bin/python vllm==0.11.0 torch==2.8.0 transformers==4.57.6 numpy==2.2.6 huggingface_hub==0.36.2 xformers==0.0.32.post1 triton==3.4.0
rm -rf $D/uv-cache
echo SETUP-DONE
