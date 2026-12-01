"""XPO-036: offline executable evidence orchestration, not a unified runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.genesis_lab import canonical, strict_json, read_regular
MAX_ARTIFACT=12*1024*1024
MAX_TOTAL=32*1024*1024
MAX_INDEX=65536
MAX_REPORT=512*1024
TIMEOUT=240
# Fixed paths/commands; no artifact can select code or dependency roots.
PHASES=(
 (28,'modular_traversal','modular_traversal','mathematical',{'cases':448,'canonical_walks':7,'large_indices':14}),
 (29,'coupled_phase','coupled_phase','mathematical',{'samples':792,'phase_cycle':110}),
 (30,'complete_state','complete_state','state simulation',{'cases':280}),
 (31,'developmental_continuity','developmental_continuity','state simulation',{'cases':128}),
 (32,'nested_phase','nested_phase','mathematical',{'states':36,'small_alignments':60,'canonical_alignments':4}),
 (33,'operator_residency','operator_residency','actual fixture-file reads',{'cases':176}),
 (34,'historical_replay','historical_replay','state simulation',{'cases':120,'checkpoints':288,'inverse_addresses':24,'reversible_transforms':257}),
 (35,'recurrence_interop','recurrence_interop','actual native fixture APIs / simulated routing metadata',{'cases':6}),
)
NAMES={f'XPO-{p[0]:03d}.json' for p in PHASES}|{'index.json','summary.json','report.html'}


def require(ok,reason):
    if not ok:raise ValueError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def run_script(path,raw=None,extra=(),dependencies=None,limit=MAX_ARTIFACT):
    env=dict(os.environ)
    for key in ('NODE_OPTIONS','PYTHONOPTIMIZE','PYTHONPATH'):env.pop(key,None)
    env['PYTHONDONTWRITEBYTECODE']='1'
    if dependencies is not None:env['XPO035_DEPENDENCIES']=str(Path(dependencies).resolve())
    command=['node' if path.endswith('.mjs') else sys.executable,str(ROOT/path),*map(str,extra)]
    with tempfile.TemporaryFile() as output,tempfile.TemporaryFile() as errors:
        try:r=subprocess.run(command,input=raw,stdout=output,stderr=errors,cwd=ROOT,env=env,timeout=TIMEOUT)
        except subprocess.TimeoutExpired as error:raise ValueError(path+': deadline') from error
        errors.seek(0)
        require(r.returncode==0,path+': failed: '+errors.read(512).decode('utf8','replace'))
        output.seek(0);result=output.read(limit+1)
    require(len(result)<=limit,path+': output limit')
    return result


def paths(phase):
    number,module,test,*_=phase
    return (f'scripts/{module}_lab.py',f'scripts/verify_{module}.mjs',f'tests/test_{test}.py')


def sources():
    names={'.github/workflows/recurrence-laboratory-e0.yml',
           'scripts/recurrence_lab.py','scripts/genesis_lab.py','scripts/recurrence_report.py',
           'templates/recurrence-report.html','scripts/recurrence_native.mjs',
           'scripts/emet_ecosystem.py','docs/convergence/xpo-035-audit.json',
           'src/weight_streaming.py','src/modular-traversal.mjs','src/coupled-phase.mjs',
           'src/recurrence-report-math.mjs'}
    for phase in PHASES:
        names.update(paths(phase));names.add('src/'+phase[1]+'.py')
    for folder in ('src','scripts','tests'):
        names.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*')
                     if p.is_file() and p.suffix in ('.py','.mjs','.js','.json'))
    require(len(names)<=512,'source manifest budget')
    return [dict(path=name,sha256=sha(read_regular(ROOT/name,MAX_ARTIFACT))) for name in sorted(names)]


def parse_artifacts(raws):
    data={}
    for phase in PHASES:
        number,_,_,kind,counts=phase;name=f'XPO-{number:03d}.json';raw=raws[name]
        value=strict_json(raw)
        require(type(value) is dict and value.get('schema')==f'xpo-{number:03d}-e0',name+': schema')
        for key,count in counts.items():
            require(type(value.get(key)) is list and len(value[key])==count,name+': record count')
        require(raw==canonical(value),name+': canonical bytes')
        data[number]=value
    return data


def index_for(raws,data):
    entries=[]
    for phase in PHASES:
        number,_,_,kind,counts=phase;producer,oracle,test=paths(phase);name=f'XPO-{number:03d}.json'
        entries.append(dict(id=f'XPO-{number:03d}',artifact=name,schema=data[number]['schema'],
                            bytes=len(raws[name]),sha256=sha(raws[name]),case_counts=counts,
                            evidence_class=kind,producer=producer,oracle=oracle,test=test,
                            reference_replay='MATCHED',oracle_result='PASS',test_result='PASS'))
    return dict(schema='xpo-036-lab-v1',authority='NONE',synthetic=True,status='LOCAL_VERIFIED',
                scope='Eight separate research protocols; unified orchestration and inspection only',
                entries=entries,sources=sources(),report_math_result='PASS',
                blocked_native_bindings=[x for x in data[35]['audit']['repositories']
                                         if x['status']=='BLOCKED' or x['repository'].endswith('/PhiOS')],
                limits=dict(artifact_bytes=MAX_ARTIFACT,total_bytes=MAX_TOTAL,index_bytes=MAX_INDEX,
                            report_bytes=MAX_REPORT,child_timeout_seconds=TIMEOUT),
                native_clock_execution=False,independent_maintainer_reproduction=False,
                timing='Separate XPO-033 timing artifact; not part of this deterministic bundle',
                integrity='Source/artifact consistency and executable reference/oracle replay; not authenticated attestation')


def render(data,index):
    from scripts.recurrence_report import report
    raw=report(data,index)
    require(len(raw)<=MAX_REPORT,'report limit')
    return raw


def summarize(data,index):
    from scripts.recurrence_report import summary
    raw=canonical(summary(data,index))
    require(len(raw)<=MAX_REPORT,'summary limit')
    return raw


def verify_all(raws,dependencies,replay=True):
    run_script('tests/recurrence-report-math.mjs',limit=4096)
    for phase in PHASES:
        producer,oracle,test=paths(phase);name=f'XPO-{phase[0]:03d}.json'
        # Reject inconsistent mathematics before launching more expensive tests.
        run_script(oracle,raws[name],limit=4096)
        run_script(test,dependencies=dependencies,limit=65536)
        if phase[0] in (28,29):
            run_script('tests/'+('modular-traversal' if phase[0]==28 else 'coupled-phase')+'-conformance.mjs',limit=65536)
        if replay:
            extra=('--dependencies',dependencies) if phase[0]==35 else ()
            fresh=canonical(strict_json(run_script(producer,extra=extra)))
            require(fresh==raws[name],name+': reference replay mismatch')


def snapshot(directory):
    directory=Path(directory)
    require(directory.is_dir() and not directory.is_symlink(),'regular bundle directory')
    require({x.name for x in directory.iterdir()}==NAMES,'missing or extra artifact')
    result={};total=0
    for name in sorted(NAMES):
        limit=MAX_INDEX if name=='index.json' else MAX_REPORT if name in ('report.html','summary.json') else MAX_ARTIFACT
        raw=read_regular(directory/name,limit);total+=len(raw)
        require(total<=MAX_TOTAL,'bundle byte limit');result[name]=raw
    return result


def consistency(raws):
    try:
        data=parse_artifacts(raws);index=index_for(raws,data)
        require(raws['index.json']==canonical(index),'index/source/evidence mismatch')
        require(raws['summary.json']==summarize(data,index),'summary mismatch')
        require(raws['report.html']==render(data,index),'report mismatch')
        return data,index
    except (KeyError,TypeError,AttributeError,IndexError,RecursionError) as error:
        raise ValueError('malformed recurrence bundle') from error


def check(directory,dependencies):
    raws=snapshot(directory);data,index=consistency(raws)
    run_script('tests/recurrence-report-controls.mjs',raws['report.html'],limit=4096)
    verify_all(raws,dependencies,replay=True)
    return index


def generate(destination,dependencies):
    destination=Path(destination)
    require(not destination.exists() and not destination.is_symlink(),'destination already exists')
    destination.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix='.recurrence-',dir=destination.parent))
    try:
        raws={}
        for phase in PHASES:
            producer,_,_=paths(phase);name=f'XPO-{phase[0]:03d}.json'
            extra=('--dependencies',dependencies) if phase[0]==35 else ()
            raws[name]=canonical(strict_json(run_script(producer,extra=extra)))
            require(sum(map(len,raws.values()))<=MAX_TOTAL,'bundle byte limit')
            (staging/name).write_bytes(raws[name])
        data=parse_artifacts(raws)
        verify_all(raws,dependencies,replay=True)
        index=index_for(raws,data)
        (staging/'index.json').write_bytes(canonical(index))
        (staging/'summary.json').write_bytes(summarize(data,index))
        (staging/'report.html').write_bytes(render(data,index))
        consistency(snapshot(staging))
        run_script('tests/recurrence-report-controls.mjs',(staging/'report.html').read_bytes(),limit=4096)
        require(not destination.exists() and not destination.is_symlink(),'destination already exists')
        staging.rename(destination)
        return index
    finally:
        if staging.exists():shutil.rmtree(staging)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('generate','check'));parser.add_argument('directory',type=Path)
    parser.add_argument('--dependencies',type=Path,required=True);args=parser.parse_args()
    try:index=generate(args.directory,args.dependencies) if args.operation=='generate' else check(args.directory,args.dependencies)
    except (ValueError,OSError) as error:parser.exit(1,'Recurrence laboratory refused: '+str(error)+'\n')
    print('Coupled Recurrence: eight protocols, independent oracles and focused suites passed; native binding limits retained; authority NONE')
