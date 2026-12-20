"""Execute the supplied computational cells with frozen reference formulas."""
import contextlib,json,os
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parent
CASES={
 "grid":("F at_goal & G !collide",(19,21,23,24,26,28,30,36,37,38),(9,3,17,8,4,6),(1,2)),
 "classroom":("F (at_desk & F (at_seat & F at_door)) & G !collide & G !near_board",(18,20,22,23,25,27,29,31,38,39,40),(48,5,173,125,30,30),(7,1)),
}
def run(name):
 formula,cells,expected,trap=CASES[name]
 nb=json.loads((BASE/f"input/nl2fl_{name}.ipynb").read_text())
 fallback=name=="classroom" and os.environ.get("G06_DFA_BACKEND")=="independent"
 out=BASE/"evidence"/(name+"-fallback" if fallback else name); out.mkdir(exist_ok=True)
 scope={"__name__":"__g06_reference__","os":os,"formula":formula,"display":lambda *args:None}
 os.chdir(out)
 try:
  with (out/"execution.log").open("w") as log,contextlib.redirect_stdout(log):
   for i in (3,5,7,*cells):
    code="".join(nb["cells"][i]["source"])
    if fallback and i==22:
     from reference_backend import classroom_dfa
     scope["classroom_dfa"]=classroom_dfa
     code=code.replace("dfa = LTLfParser()(formula).to_automaton()",
                       "parsed_formula = LTLfParser()(formula)\ndfa = classroom_dfa(formula, [frozenset(l) for l in LABELS])")
    if i==cells[-1]:
     # Definition is executed unchanged. Capture return values from both calls.
     code=code.split('print("=== nothing goes wrong')[0]
     scope["heading_of"]=lambda a,b:(b[0]-a[0],b[1]-a[1])
     scope.update(dict.fromkeys(("MUTED","RED","ORANGE","GREEN"),None))
    print("CELL",i)
    exec(compile(code,f"nl2fl_{name}.ipynb:cell-{i}","exec"),scope)
   run=scope["run"]
   nominal,disturbed=run(),run(trap=trap)
  counts=[scope["statenum"](key) for key in ("ROOM","SPEC","PRODUCT","TRIMMED")]
  reg={k:sorted(v) for k,v in scope["REGIONS"].items()} if "REGIONS" in scope else {}
  result=dict(case=name,formula=formula,counts=counts,nominal=nominal,disturbed=disturbed,blocked=trap,
              width=scope["WIDTH"],height=scope["HEIGHT"],labels=[[c,scope["label"](c)] for c in scope["CELLS"]],regions=reg)
  from formal import Formula
  f=Formula(formula,{a for c in scope["CELLS"] for a in scope["label"](c)})
  for route in (nominal,disturbed):
   assert all(abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(route,route[1:]))
   assert all(c in scope["CELLS"] for c in route)
   assert f.truth([set(scope["label"](c)) for c in route])
  assert [*counts,len(nominal)-1,len(disturbed)-1]==list(expected),result
  (out/"result.json").write_text(json.dumps(result,indent=2))
  return result
 finally: os.chdir(BASE)
if __name__=="__main__":
 for name in sys.argv[1:] or CASES:
  r=run(name);print(name,r["counts"],len(r["nominal"])-1,len(r["disturbed"])-1)
