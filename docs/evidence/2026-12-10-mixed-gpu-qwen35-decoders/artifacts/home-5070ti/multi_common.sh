# sourced by the per-machine queues: needs HFHUB (the hub dir), PY011 (vLLM 0.11), PY032 (vLLM 0.32), SRC (HeteroES src), TAG
model_paths() { while read -r repo rev; do echo "$HFHUB/models--${repo//\//--}/snapshots/$rev"; done < models.txt; }
step() { echo "== $(date +%T) start $1"; }
done_() { echo "== $(date +%T) end $1 exit $2"; }
run_a() {  # run_a NAME [probe_a args]
    local name=$1; shift; step "$name"
    VLLM_ENABLE_V1_MULTIPROCESSING=0 HF_HUB_OFFLINE=1 $PY011 probe_a.py --out "$name.json.gz" "$@" > "$name.log" 2>&1; done_ "$name" $?
}
run_m1() {
    step m1-$TAG; PYTHONPATH=$SRC HF_HUB_OFFLINE=1 $PY032 m1_layer1.py m1-$TAG.json $(model_paths) > m1-$TAG.log 2>&1; done_ m1-$TAG $?
}
run_m2() {
    for p in $(model_paths); do
        local short=$(echo "$p" | sed 's|.*/models--||; s|/snapshots/.*||'); step "m2-$short-$TAG"
        PYTHONPATH=$SRC HF_HUB_OFFLINE=1 timeout 900 $PY032 m2_vllm_attach.py "$p" "m2-$short-$TAG.json" > "m2-$short-$TAG.log" 2>&1; done_ "m2-$short-$TAG" $?
    done
}
A15="--model Qwen/Qwen2.5-1.5B-Instruct --revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 --limit 30"
