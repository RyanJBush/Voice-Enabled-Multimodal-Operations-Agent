import importlib.util
from pathlib import Path


def benchmark_module():
    path = Path(__file__).resolve().parents[1] / 'benchmark' / 'run.py'
    spec = importlib.util.spec_from_file_location('benchmark_run', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_frozen_manifest_and_wer():
    module = benchmark_module()
    module.verify_manifest()
    assert module.wer('What is the error rate?', 'What is the error rate?') == 0
    assert module.wer('one two three', 'one four three') == 1 / 3


def test_provenance_hash_changes_with_prompt_file(tmp_path, monkeypatch):
    module = benchmark_module()
    names = ('triage.py', 'real_adapters.py', 'speech_adapter.py', 'benchmark/run.py')
    for name in names:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('original', encoding='utf-8')
    monkeypatch.setattr(module, 'PROJECT', tmp_path)
    before = module.code_hashes()
    (tmp_path / 'real_adapters.py').write_text('changed prompt', encoding='utf-8')
    after = module.code_hashes()
    assert set(before) == set(names)
    assert before['real_adapters.py'] != after['real_adapters.py']
    assert before['triage.py'] == after['triage.py']
