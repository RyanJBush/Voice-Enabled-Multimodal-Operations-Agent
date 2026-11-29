"""Read-only verification of frozen run002; no models or semantic scoring."""
import hashlib, json, statistics
from pathlib import Path
import jsonschema
from run import wer
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent
RUN=ROOT/'results/run-002-attempt-2'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    counts={}
    for dataset in (ROOT, ROOT/'v2'):
        lines=(dataset/'MANIFEST.sha256').read_text().splitlines()
        for line in lines:
            expected,name=line.split('  ',1)
            assert digest(dataset/name)==expected,name
        counts[dataset.name]=len(lines)
    meta=json.loads((RUN/'run-meta.json').read_text())
    assert digest(ROOT/'v2/MANIFEST.sha256')==meta['fixture_manifest_sha256']
    live_code = {}
    for name,expected in meta['code_sha256'].items():
        assert digest(RUN/'code'/name)==expected,name
        live = PROJECT/name
        live_code[name] = ('matches run 002' if live.is_file() and digest(live)==expected
                           else 'code changed since run 002')
    schema_path=PROJECT/'schema/result-v1.5.schema.json'
    assert digest(schema_path)==meta['schema_sha256']
    schema=json.loads(schema_path.read_text())
    files=sorted(RUN.glob('*-typed.json'))+sorted(RUN.glob('*-spoken.json'))
    assert len(files)==12
    pipeline=[]; process=[]; word_errors=[]; results={}; digests=set(); speech_digests=set()
    for p in files:
        record=json.loads(p.read_text()); r=json.loads(record['stdout'])
        jsonschema.validate(r,schema)
        assert record['exit_code']==0 and r['status']=='ok'
        assert r['note_action']=='not_requested'
        results[p.stem]=r
        pipeline.append(r['metrics']['total_seconds']); process.append(record['process_seconds'])
        digests.add(r['execution']['vision_digest'])
        if p.stem.endswith('spoken'):
            question=(ROOT/'v2/fixtures'/p.stem.rsplit('-',1)[0]/'question.txt').read_text()
            measured=wer(question,r['transcription']['text'])
            assert record['wer']==measured
            word_errors.append(measured); speech_digests.add(r['execution']['speech_digest'])
    paired_equal={}
    for case in sorted((ROOT/'v2/fixtures').iterdir()):
        typed,spoken=(results[f'{case.name}-{mode}'] for mode in ('typed','spoken'))
        paired_equal[case.name]=all(typed[k]==spoken[k] for k in ('answer','observations','uncertainties','conflicts','note_proposal'))
    offline={}
    for mode in ('typed','spoken'):
        p=PROJECT/f'evidence/offline/{mode}.json'
        r=json.loads(p.read_text(encoding='utf-16'))
        jsonschema.validate(r,schema)
        assert r['status']=='ok' and '4.8 %' in r['answer'] and r['note_action']=='not_requested'
        offline[mode]='schema valid, correct 4.8% answer, no write'
    network=json.loads((PROJECT/'evidence/offline/network-state.json').read_text(encoding='utf-8-sig'))
    assert network['radio_during']=='Off' and network['restored'] is True
    assert all(a['Status']=='Disconnected' for a in network['physical_adapters_during'])
    assert all(r['exit_code']==0 and r['radio_state']=='Off' for r in network['runs'])
    old_schema=json.loads((PROJECT/'schema/result-v1.4.schema.json').read_text())
    old_files=list((ROOT/'results/run-001').glob('*.json'))
    for p in old_files: jsonschema.validate(json.loads(json.loads(p.read_text())['stdout']),old_schema)
    def stats(values): return {'min':min(values),'median':statistics.median(values),'max':max(values)}
    return {'stored_code_snapshots':'verified', 'live_code':live_code,
            'frozen_file_counts':counts,'run001_results_schema_valid':len(old_files),
            'run002_results_schema_valid':len(files),'pipeline_seconds':stats(pipeline),
            'process_seconds':stats(process),'spoken_wer':word_errors,'paired_analysis_equal':paired_equal,
            'vision_digests':sorted(digests),'speech_digests':sorted(speech_digests),'offline':offline}
if __name__=='__main__': print(json.dumps(verify(),indent=2))
