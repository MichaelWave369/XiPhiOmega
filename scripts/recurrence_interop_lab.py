"""Pinned native storage/transform/routing/refusal witnesses, no live authority."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.recurrence_interop import fixtures, decode
from src.complete_state import canonical
from scripts.emet_ecosystem import check_checkout, command, require

ROOT=Path(__file__).resolve().parents[1]
PINS={'memory':'d6e5ab1bead458d9af37636d2e81782bf4314276',
      'altermath':'919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8',
      'mesh':'7912d5bab40effb621906833f0ab83bad511018f',
      'phios':'60c7fa5917ba42db7eabcb49849d81843885a583'}
ROLES={'memory':'PhiMemory9','altermath':'Altermath','mesh':'NBGPocketMesh','phios':'PhiOS'}


def load_module(path,name):
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module)
    return module


def storage_witness(module,raw,kind):
    text=raw.decode('ascii')
    with tempfile.TemporaryDirectory(prefix='xpo-035-memory-') as temporary:
        path=Path(temporary)/'new-fixture.sqlite'
        require(not path.exists(),'new fixture path')
        with module.MemoryEngine(path) as engine:
            source=engine.create_blob('xpo-035-source');target=engine.create_blob('xpo-035-target')
            memory=engine.enter(source,text,'xpo-035/v1/'+kind)
            initial=engine.memory(memory)
            require(initial['content']==text,'native store content')
            try:
                engine.enter(source,text)
            except module.MemoryError9:
                duplicate=True
            else:
                raise ValueError('native duplicate was admitted')
            transferred=engine.transfer(memory,target)
            child=engine.memory(transferred)
            require(child['content']==text and child['parent_memory_id']==memory,'native transfer')
            source_stages=[row['stage'] for row in engine.events(memory)]
            child_stages=[row['stage'] for row in engine.events(transferred)]
        with module.MemoryEngine(path) as reopened:
            require(reopened.memory(memory)['content']==reopened.memory(transferred)['content']==text,'native cold reopen')
        return dict(source_fingerprint=initial['fingerprint'],transferred_fingerprint=child['fingerprint'],
                    source_stages=source_stages,child_stages=child_stages,
                    duplicate_refused=duplicate,cold_reopen_equal=True)


def experiment(dependencies):
    require(__debug__,'non-optimized Python required')
    dependencies=Path(dependencies).resolve()
    audit=json.loads((ROOT/'docs/convergence/xpo-035-audit.json').read_text())
    for role,pin in PINS.items():
        path=dependencies/role;check_checkout(path,pin)
        entry=next(x for x in audit['repositories'] if x['repository']=='MichaelWave369/'+ROLES[role])
        require(entry['revision']==pin and entry['license']=='MIT','compatible pinned license')
        license_text=(path/'LICENSE').read_text()
        require('MIT License' in license_text and 'Permission is hereby granted' in license_text,'license file')
        blob=command(['git','hash-object',entry['source']],cwd=path).decode().strip()
        require(blob==entry['source_blob_sha'],'audited native source')
    raw_packets=fixtures()
    packets=[decode(raw,hashlib.sha256(raw).hexdigest()) for raw in raw_packets]
    metadata=[dict(kind=p['kind'],sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)) for p,raw in zip(packets,raw_packets)]
    address=packets[2]['payload']['content']['address']['index']
    phase=packets[1]['payload']['normalized_phase']
    projections=[dict(kind='address_projection_v1',bits=f'{int(address):015b}'),
                 dict(kind='normalized_phase_projection_v1',bits=''.join(f'{phase[k]:07b}' for k in ('structural','displacement','relative')))]
    native=json.loads(command(['node','scripts/recurrence_native.mjs',str(dependencies)],
                              raw=(canonical(dict(packets=metadata,projections=projections))+'\n').encode('ascii')))
    memory=load_module(dependencies/'memory/src/phimemory9/core.py','xpo035_native_memory')
    phios=load_module(dependencies/'phios/phios/emet_integrity_advisory.py','xpo035_native_phios')
    cases=[]
    for packet,raw,route in zip(packets,raw_packets,native['routes']):
        require(route['kind']==packet['kind'] and route['receipt']['decision']=='ROUTE'
                and route['receipt']['selected']['nodes']==['memory'],'native adapter route')
        storage=storage_witness(memory,raw,packet['kind'])
        try:phios.review(raw)
        except ValueError:refused=True
        else:raise ValueError('unsupported PhiOS packet admitted')
        cases.append(dict(packet=packet,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
                          native_memory=storage,phios_recurrence_refused=refused))
    baseline=phios.review(phios.canonical(phios.expected_report())+b'\n')
    require(baseline['status']=='HELD' and baseline['execution_authorized'] is False,'native E8 baseline')
    for role,pin in PINS.items():check_checkout(dependencies/role,pin)
    return dict(schema='xpo-035-e0',synthetic=True,authority='NONE',audit=audit,cases=cases,
                native=native,phios_baseline_held=True,native_clock_execution=False,
                excluded_native_metadata=['UUIDs','wall timestamps','temporary paths'],
                limitations='Opaque storage and bit transforms; routing metadata is SIMULATED; no native clock engine, trust custody or live authority')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dependencies',type=Path,required=True)
    args=parser.parse_args()
    print(canonical(experiment(args.dependencies)))
