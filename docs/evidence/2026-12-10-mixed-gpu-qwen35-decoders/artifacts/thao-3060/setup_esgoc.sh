#!/bin/bash
# The original ES environment, matching the home machine (vLLM 0.11.0, transformers 4.57.6, Ray 2.60.1, Python 3.12.13)
D=~/vllm-probe-20261209; cd $D
export UV_CACHE_DIR=$D/uv-cache UV_PYTHON_INSTALL_DIR=$D/python PIP_NO_CACHE_DIR=1
bootstrap/bin/uv venv -q --python 3.12.13 venv-esgoc || exit 1
bootstrap/bin/uv pip install -q --python venv-esgoc/bin/python "vllm==0.11.0" "transformers==4.57.6" "ray[default]==2.60.1" accelerate datasets matplotlib psutil || exit 1
venv-esgoc/bin/python -c "import vllm, ray, torch, transformers, sys; print(vllm.__version__, ray.__version__, torch.__version__, transformers.__version__, sys.version.split()[0])"
rm -rf $D/uv-cache
echo SETUP-ESGOC-DONE
