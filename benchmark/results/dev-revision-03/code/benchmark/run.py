"""Run frozen paired fixtures; no scoring facts are passed to the CLI/model."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent


def code_hashes():
    names = ('triage.py', 'real_adapters.py', 'speech_adapter.py', 'benchmark/run.py')
    return {name: hashlib.sha256((PROJECT / name).read_bytes()).hexdigest() for name in names}


def wer(reference, hypothesis):
    tokenize = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    ref, hyp = tokenize(reference), tokenize(hypothesis)
    previous = list(range(len(hyp) + 1))
    for i, left in enumerate(ref, 1):
        current = [i]
        for j, right in enumerate(hyp, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j-1] + (left != right)))
        previous = current
    return previous[-1] / len(ref) if ref else None


def verify_manifest():
    for line in (ROOT / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1)
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('frozen benchmark mismatch: ' + name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--speech-model-dir', required=True)
    parser.add_argument('--output', required=True, help='new output directory')
    parser.add_argument('--dataset', type=Path, default=ROOT, help='directory with fixtures and MANIFEST.sha256')
    parser.add_argument('--split', choices=['all', 'dev', 'eval'], default='all')
    parser.add_argument('--modes', choices=['both', 'typed', 'spoken'], default='both')
    args = parser.parse_args()
    dataset = args.dataset.resolve()
    for line in (dataset / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1)
        if hashlib.sha256((dataset / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('frozen benchmark mismatch: ' + name)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    hashes = code_hashes()
    metadata = {'started_utc': datetime.now(timezone.utc).isoformat(), 'code_sha256': hashes,
                'fixture_manifest_sha256': hashlib.sha256((dataset / 'MANIFEST.sha256').read_bytes()).hexdigest(),
                'split': args.split, 'modes': args.modes,
                'python': sys.version, 'order': 'typed then spoken; no warm-up; cache effects possible'}
    for name in hashes:
        target = output / 'code' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((PROJECT / name).read_bytes())
    metadata['schema_sha256'] = hashlib.sha256((PROJECT / 'schema/result-v1.5.schema.json').read_bytes()).hexdigest()
    (output / 'run-meta.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    for fixture in sorted((dataset / 'fixtures').iterdir()):
        if not fixture.is_dir(): continue
        if args.split != 'all' and not fixture.name.startswith(args.split + '-'): continue
        question = (fixture / 'question.txt').read_text(encoding='utf-8')
        for mode in (('typed', 'spoken') if args.modes == 'both' else (args.modes,)):
            if code_hashes() != hashes:
                raise RuntimeError('code changed during benchmark')
            cmd = [sys.executable, str(PROJECT / 'triage.py'), '--real', '--request-id', fixture.name + '-' + mode,
                   '--image', str(fixture / 'dashboard.png')]
            if (fixture / 'log.txt').exists(): cmd += ['--log', str(fixture / 'log.txt')]
            cmd += ['--text', question] if mode == 'typed' else ['--audio', str(fixture / 'question.wav'), '--speech-model-dir', args.speech_model_dir]
            started = time.perf_counter()
            proc = subprocess.run(cmd, cwd=PROJECT, capture_output=True, text=True, timeout=300)
            elapsed = time.perf_counter() - started
            if code_hashes() != hashes:
                raise RuntimeError('code changed during benchmark call')
            record = {'exit_code': proc.returncode, 'stdout': proc.stdout, 'stderr': proc.stderr, 'wer': None,
                      'process_seconds': elapsed}
            try:
                result = json.loads(proc.stdout)
                if mode == 'spoken' and result.get('status') == 'ok':
                    record['wer'] = wer(question, result['transcription']['text'])
            except (ValueError, KeyError):
                pass
            (output / f'{fixture.name}-{mode}.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
            print(f'{fixture.name} {mode}: exit {proc.returncode}', flush=True)


if __name__ == '__main__':
    main()
