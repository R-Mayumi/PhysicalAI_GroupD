import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/"sim"))
from execution import local_model
from formal import Formula
from intent import ADDITIONAL,query_intent
from translate import CASES,VOCAB,cases_equivalent,query
target=Path("evidence/comparison");target.mkdir(exist_ok=True)
pid=local_model.start()
try:
    with (target/"results.jsonl").open("w") as log:
        for name,(text,expected) in {**CASES,**ADDITIONAL}.items():
            for method in ("direct","structured"):
                row=dict(case=name,group="same9" if name in CASES else "holdout",method=method,
                         text=text,expected=expected,syntax=False,semantic=False)
                path=target/f"{name}-{method}.json"
                try:
                    if method=="direct":actual=query(text,path)
                    else:row["intent"],actual=query_intent(text,path)
                    row["actual"]=actual
                    if actual is not None:Formula(actual,VOCAB)
                    row["syntax"]=True
                    row["semantic"],row["counterexample"]=cases_equivalent(actual,expected)
                except (ValueError,RuntimeError,OSError,KeyError) as exc:row["error"]=str(exc)
                if path.exists():row["elapsed_s"]=json.loads(path.read_text()).get("elapsed_s")
                print(json.dumps(row,ensure_ascii=False),file=log,flush=True)
finally:local_model.stop(pid)
