"""The published course is usable as standalone downloads using the public SDK."""

import ast
from dataclasses import fields
import inspect
import json
import linecache
from pathlib import Path
import re
import socket
import subprocess
import sys

import pytest

from heteroes import sdk, sdk_lab
from heteroes.v3.scoring import DECLARATIVE

ROOT = Path(__file__).resolve().parents[2] / "notebooks"


def catalog():
    return json.loads((ROOT / "catalog.json").read_text())


def lesson(n):
    return json.loads((ROOT / catalog()[n]["file"]).read_text())["cells"]


def code_of(cell):
    return "".join(cell["source"])


def execute(cells, **values):
    ns = {"__name__": "__main__", **values}
    for cell in cells:
        if cell["cell_type"] == "code":
            source = code_of(cell)
            filename = f"<ipython-input-{cell['id']}>"
            linecache.cache[filename] = len(source), None, source.splitlines(True), filename
            exec(compile(source, filename, "exec"), ns)
    return ns


def test_course_rebuild_and_api_index(tmp_path):
    items = catalog()
    assert len(items) == len({i["file"] for i in items}) == 17
    assert items[1]["file"] == "researcher.ipynb"
    subprocess.run([sys.executable, "-I", str(ROOT / "build_researcher.py"), "--out", str(tmp_path)], check=True)
    assert (ROOT / "catalog.json").read_bytes() == (tmp_path / "catalog.json").read_bytes()
    index = "\n".join(map(code_of, lesson(0)))
    api = set()
    for module in (sdk, sdk_lab):
        for name, obj in vars(module).items():
            if name.startswith("_") or getattr(obj, "__module__", "") != module.__name__:
                continue
            api.add(name)
            if inspect.isclass(obj):
                api.update(
                    f"{name}.{attr}"
                    for attr in vars(obj)
                    if not attr.startswith("_")
                    and (callable(getattr(obj, attr)) or isinstance(vars(obj)[attr], property))
                )
    options = {f.name for f in fields(sdk.ESConfig)}
    api.update("ESConfig." + field for field in options)
    seen = set()
    for n, item in enumerate(items):
        name = item["file"]
        assert name in index and Path(name).name == name
        assert (ROOT / name).read_bytes() == (tmp_path / name).read_bytes()
        cells = lesson(n)
        assert len({cell["id"] for cell in cells}) == len(cells)
        markdown = "\n".join(code_of(c) for c in cells if c["cell_type"] == "markdown")
        assert item["title"] in markdown
        if n:
            assert "Bài tập" in markdown and "Lỗi" in markdown
        for cell in cells:
            if cell["cell_type"] != "code":
                continue
            assert not cell["outputs"] and cell["execution_count"] is None
            text = code_of(cell)
            tree = ast.parse(text)
            for symbol in cell["metadata"].get("api", []):
                assert symbol in api and re.search(r"\b" + symbol.split(".")[-1] + r"\b", text)
                assert f"`{symbol}`" in index and cell["id"] in index
                if symbol.startswith("ESConfig.") and symbol != "ESConfig.to_config":
                    assert any(
                        isinstance(node, ast.keyword) and node.arg == symbol.split(".")[1] for node in ast.walk(tree)
                    )
                seen.add(symbol)
    assert api == seen


@pytest.mark.parametrize("n", range(17))
def test_run_all_offline(n, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("MPLBACKEND", "Agg")

    def blocked(*args, **kwargs):
        pytest.fail("Run All tried to sign in, download, submit, cancel or request input")

    for owner, key in [
        (sdk_lab.Lab, "connect"),
        (sdk_lab.Lab, "from_session"),
        (sdk_lab.Lab, "request"),
        (sdk_lab.Lab, "submit"),
        (sdk_lab.Lab, "qualify"),
        (sdk_lab.Model, "from_hf"),
        (sdk_lab.Run, "cancel"),
        (sdk_lab.Run, "derive_model"),
    ]:
        monkeypatch.setattr(owner, key, blocked)
    if n != 16:
        monkeypatch.setattr(socket.socket, "connect", blocked)
    ns = execute(lesson(n), input=blocked)
    if n in (1, 12, 13, 14, 15):
        spec = ns["trainer"].lab_spec()
        assert spec["population"] == 8 and spec["generations"] == 3 and "evalChunk" not in spec
        assert ns["data"].counts["train"] >= spec["data"]["batchSize"]
        assert (
            spec["scorer"]["name"]
            == {1: "last-integer", 12: "boxed-number", 13: "countdown", 14: "choice-letter", 15: "support"}[n]
        )
    if n == 5:
        assert set(ns["scores"]) == set(DECLARATIVE)
        for result in ns["scores"].values():
            assert result[0] == 1 and result[1] < 1 and result[2] == 0
    if n == 6:
        assert all(ns["config"][part]["kind"] == "python" for part in ("scorer", "coefficientRule"))
        assert ns["config"]["data"]["sampler"]["kind"] == "python"
    if n == 9:
        assert ns["summary"]["partialTimeline"] and ns["summary"]["completedPerDevice"] == {"a": 2, "b": 1}
    if n == 16:
        assert ns["lineage"]["weightsSha256"] == ns["parent"] and ns["parent"]
        assert (ns["run_b"] / "ledger.sqlite").is_file()


def test_demo_lab_branch_builds_a_managed_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cells = json.loads((ROOT / "demo.ipynb").read_text())["cells"]
    code = next(code_of(c) for c in cells if c["cell_type"] == "code" and "RUN_ON_LAB =" in code_of(c))
    recorder = []
    model = sdk_lab.Model("org/m", "m", "d" * 40, "REFERENCE", {})
    rows = [{"prompt": str(i), "answer": i} for i in range(100)]

    class Demo:
        def devices(self):
            return []

        def submit(self, trainer, *args, **kwargs):
            recorder.append(trainer.lab_spec())
            return type("Result", (), {"watch": lambda self: None})()

    monkeypatch.setattr(sdk_lab.Lab, "connect", lambda *a, **kw: Demo())
    monkeypatch.setattr(sdk_lab.Model, "from_hf", lambda *a, **kw: model)
    args = sdk.ESConfig(model_id="org/m", model_path="m", train_dataset="data.jsonl")
    scorer = {"name": "boxed-number"}
    exec(
        code.replace("RUN_ON_LAB = False", "RUN_ON_LAB = True"),
        dict(
            input=lambda _: "example",
            rows=rows,
            args=args,
            SCORER=scorer,
            PINNED_MODEL_ID=model.id,
            PINNED_REVISION=model.revision,
            ESTrainer=sdk.ESTrainer,
            ESConfig=sdk.ESConfig,
            trainer=sdk.ESTrainer(args, scorer=scorer),
        ),
    )
    assert recorder[0]["model"]["source"] == "REFERENCE"


def test_all_scorers_in_the_laptop_lesson_work_without_pytorch(tmp_path):
    source = """
import sys
sys.path.insert(0, sys.argv[1])
from heteroes.v3.scoring import DECLARATIVE, score
raw = {"name": "answer-line-integer", "version": 1, "kind": "declarative", "config": {}}
assert score(raw, ["Answer: 7 (step 1)"], [{"answer":7}]) == (1, [1.0])
assert 'torch' not in sys.modules
"""
    subprocess.run([sys.executable, "-I", "-S", "-c", source, str(ROOT.parent / "src")], cwd=tmp_path, check=True)
