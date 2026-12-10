set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
cd $D
export UV_CACHE_DIR=$D/uv-cache032 UV_PYTHON_INSTALL_DIR=$D/python PIP_NO_CACHE_DIR=1
if [ ! -x bootstrap/bin/uv ]; then python3 -m venv bootstrap && bootstrap/bin/pip install --no-cache-dir -q uv; fi
bootstrap/bin/uv venv -q --python 3.12 venv032
bootstrap/bin/uv pip install -q --python venv032/bin/python vllm==0.32.0
rm -rf $D/uv-cache032
venv032/bin/python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__)"
echo SETUP032-DONE
