from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.historical_replay import build, pin, verify, checkpoint, resume, inverse_address, reverse_bits, digest
from src.coupled_phase import coupled_period
from src.complete_state import canonical, observe, compare
from src.modular_traversal import period


def experiment():
    cases, checkpoints, inverse = [], [], []
    for depth in (1,4,64):
        for operator in ("1","37","-37","73","-73","36","72","0"):
            config=dict(depth=depth,origin="0",operator=operator)
            delta=str(coupled_period(depth,operator))
            plans={
                'lineage_only':[dict(kind='advance',delta=delta)],
                'memory_change':[dict(kind='add',delta=delta,key='alpha',amount=3)],
                'compensation':[dict(kind='add',delta=delta,key='alpha',amount=3),
                                dict(kind='link',delta=delta,edge=['alpha','gamma']),
                                dict(kind='add',delta=delta,key='alpha',amount=-3),
                                dict(kind='unlink',delta=delta,edge=['alpha','gamma'])],
                'address_only':[dict(kind='advance',delta=str(period(depth,operator)))],
                'destructive':[dict(kind='add',delta=delta,key='alpha',amount=13),
                               dict(kind='erase',delta=delta,key='alpha'),
                               dict(kind='add',delta=delta,key='alpha',amount=22)]}
            for name, commands in plans.items():
                journal=build(config,commands);retained=pin(journal)
                final=verify(journal,retained)
                index=len(cases)
                cases.append(dict(name=name,journal=journal,retained_pin=retained,final_commitment=digest(final)))
                for step in sorted({0,len(commands)//2,len(commands)}):
                    saved=checkpoint(journal,step,retained)
                    checkpoint_pin=digest(saved)
                    restored=resume(saved,journal['records'][step:],retained,checkpoint_pin)
                    assert restored==final
                    checkpoints.append(dict(case=index,checkpoint=saved,checkpoint_pin=checkpoint_pin,
                                            replayed_events=len(commands)-step,endpoint=digest(restored)))
                if name=='lineage_only':
                    movement=build(config,[dict(kind='advance',delta='369')])
                    inverse.append(inverse_address(verify(movement,pin(movement))))
    transforms=[dict(before=f'{value:015b}',after=reverse_bits(f'{value:015b}'),
                     restored=reverse_bits(reverse_bits(f'{value:015b}')))
                for value in (*range(256),20735)]
    return dict(schema='xpo-034-e0',cases=cases,checkpoints=checkpoints,inverse_addresses=inverse,
                reversible_transforms=transforms,
                information_loss=dict(prior_values=[9,22],erased_values=[0,0],unique_payload_inverse=False,
                                      retained_checkpoint_can_preserve_prior_value=True))


if __name__=='__main__':print(canonical(experiment()))
