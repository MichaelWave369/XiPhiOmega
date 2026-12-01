"""Small verified summaries embedded into a standalone offline report."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def summary(data,index):
    equality=[]
    for row in data[30]['cases']:
        t=row['observed']['traversal']['position']
        equality.append(dict(name=row['name'],depth=t['depth'],operator=t['operator'],tick=t['tick'],
                             result=row['result'],before=row['baseline']['commitment'],after=row['observed']['commitment']))
    timelines=[]
    for row in data[31]['cases']:
        j=row['journal']
        if j['config']['depth']==4 and j['config']['operator']=='37':
            timelines.append(dict(name=row['name'],config=j['config'],events=[
                dict(kind=r['event']['command']['kind'],tick=r['event']['tick'],
                     memory=r['after']['content']['memory'],lineage=r['after']['content']['evidence_lineage']['count'])
                for r in j['records']]))
    replay=[]
    for row in data[34]['checkpoints']:
        case=data[34]['cases'][row['case']];j=case['journal'];cp=row['checkpoint'];step=cp['step']
        replay.append(dict(name=case['name'],config=j['config'],step=step,count=cp['record_count'],
                           snapshot_memory=cp['snapshot']['content']['memory'],
                           snapshot_lineage=cp['snapshot']['content']['evidence_lineage']['count'],
                           suffix=[r['event']['command']['kind'] for r in j['records'][step:]],
                           final_memory=j['records'][-1]['after']['content']['memory'],
                           final_lineage=j['records'][-1]['after']['content']['evidence_lineage']['count'],
                           expected=j['endpoint'],reconstructed=row['endpoint']))
    residency=[dict(seed=c['seed'],workload=c['workload'],policy=c['policy'],capacity=c['capacity_blocks'],stats=c['stats'])
               for c in data[33]['cases']]
    return dict(schema='xpo-036-summary-v1',authority='NONE',native_clock_execution=False,
                entries=index['entries'],equality=equality,timelines=timelines,replay=replay,
                nested=dict(specifications=data[32]['specifications'],states=data[32]['states'],alignments=data[32]['canonical_alignments']),
                residency=residency,information_loss=data[34]['information_loss'],
                interop=dict(audit=data[35]['audit']['repositories'],packets=[
                    dict(kind=c['packet']['kind'],bytes=c['bytes'],sha256=c['sha256'],cold_reopen=c['native_memory']['cold_reopen_equal'])
                    for c in data[35]['cases']]))


def report(data,index):
    template=(ROOT/'templates/recurrence-report.html').read_text()
    payload=json.dumps(summary(data,index),sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).replace('<','\\u003c')
    math=(ROOT/'src/recurrence-report-math.mjs').read_text().replace('export ','')
    return template.replace('@@SUMMARY@@',payload).replace('@@MATH@@',math).encode('utf8')
