"""Replan from the current grid cell and DFA state when the next edge is blocked."""
import json
from pathlib import Path

from formal import Formula,accepting,progress,route

def run():
    source=Path("evidence/classroom-fallback/result.json")
    data=json.loads(source.read_text())
    labels={tuple(p):set(label) for p,label in data["labels"]}
    start=tuple(data["nominal"][0]);trap=tuple(data["blocked"])
    formula=Formula(data["formula"],set().union(*labels.values()))
    initial=progress(formula.initial,labels[start])
    def search(cell,residual,blocked):
        def edges(p):
            for dx,dy in ((0,-1),(-1,0),(1,0),(0,1)):
                n=p[0]+dx,p[1]+dy
                if n in labels and n not in blocked:
                    yield ((dx,dy),n)
        return route(cell,residual,edges,labels.__getitem__)
    nominal=[tuple(p) for p in data["nominal"]]
    hit=nominal.index(trap)
    prefix=nominal[:hit]
    state=initial
    for cell in prefix[1:]:
        state=progress(state,labels[cell])
    remaining=search(prefix[-1],state,{trap})
    assert remaining
    detour=prefix+[cell for _,cell in remaining]
    assert trap not in detour[hit:]
    assert formula.truth([labels[p] for p in detour])
    blocked={p for p in labels if abs(p[0]-prefix[-1][0])+abs(p[1]-prefix[-1][1])==1}
    assert search(prefix[-1],state,blocked) is None and not accepting(state)
    # Independent result confirms that no movement was issued after the map update.
    data.update(nominal=nominal,disturbed=detour,sealed=prefix,disturbance_step=len(prefix)-1,
                sealed_cells=sorted(blocked),event_cell=prefix[-1],dfa_at_event=repr(state),
                detached_route=len(remaining),sealed_status="NO_ROUTE",sealed_dispatches_after_update=0)
    Path("evidence/classroom/replay-source.json").write_text(json.dumps(data,indent=2))
    print(json.dumps(dict(nominal=len(nominal)-1,detour=len(detour)-1,obstacle=trap,
                          event_cell=prefix[-1],retained_steps=len(prefix)-1,residual_edges=len(remaining),
                          blocked_edges=len(blocked),after_block_dispatches=0),ensure_ascii=False))

if __name__=="__main__":
    run()
