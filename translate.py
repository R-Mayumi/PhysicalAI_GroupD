"""Record actual local model output; validate against independent scenario traces."""
import itertools,json
import os
from pathlib import Path
import re
import subprocess
import time
import unicodedata
from formal import Formula,progress,accepting,route
VOCAB={"at_goal","at_desk","at_seat","at_door","collide","near_board","moved"}
CURL=os.environ.get("DFRT_CURL","curl")
CASES={
 "single": ("目標地点に到達し、衝突しないで。", "F at_goal & G !collide"),
 "ordered": ("教卓、席、最後に出入口の順を守って。衝突と黒板前通過は禁止。","F (at_desk & F (at_seat & F at_door)) & G !collide & G !near_board"),
 "restricted": ("目標地点へ。黒板前は通らないで。","F at_goal & G !near_board"),
 "immobile": ("動かないでください。","G !moved"),
 "complete": ("すでに到達済みの目標地点を確認して終了。","F at_goal"),
 "contradiction": ("目標地点に到達し、同時に目標地点に絶対入らないで。","F at_goal & G !at_goal"),
 "unknown": ("月面基地に到達して。",None),
 "cancel": ("前の移動を取り消してください。","G !moved"),
 "forward": ("前に50センチ進んで。","F at_goal & G !collide"),
}
def query(text,out,*,physical=False,feedback=None):
 prompt=("日本語指示をLTLfへ翻訳。JSON objectのformulaだけを返す。対応しない目標ならformula:null。"
 "語彙 at_goal（目標に到達。50cm前進もこの目標） at_desk at_seat at_door collide near_board moved。"
 "演算子 F G ! & () のみ。取消と動かない制約は G !moved。"
 "順序は F (a & F (b & F c))。50cm前進は衝突禁止を含める。")
 if physical:
  prompt=("You translate an explicit Japanese single virtual-robot forward task to LTLf. "
          "Only the state propositions at_goal (measured displacement completed) and collide (collision) exist. "
          "Use F, G, !, &, parentheses; express eventual goal and invariant no collision with separate conjuncts. "
          "Use no additional propositions. Return JSON with formula only, null for unsupported.")
 if feedback is not None:
  prompt+=" The previous formula did not match the independently checked intent: "+json.dumps(feedback,ensure_ascii=False)
 req=dict(model="qwen3.5-4b",messages=[dict(role="system",content=prompt),dict(role="user",content=text)],
          temperature=0,stream=False,response_format={"type":"json_object"})
 t=time.monotonic()
 raw=json.loads(subprocess.check_output([CURL,"--noproxy","*","-fsS","-H","Content-Type: application/json",
   "--data-binary","@-","http://127.0.0.1:19679/v1/chat/completions"],input=json.dumps(req,ensure_ascii=False).encode()))
 elapsed=time.monotonic()-t
 out.write_text(json.dumps(dict(request=req,response=raw,elapsed_s=elapsed,corrections=0),ensure_ascii=False,indent=2))
 choice=raw["choices"][0]
 if choice["finish_reason"]!="stop":raise ValueError("incomplete response")
 payload=json.loads(choice["message"]["content"])
 if not isinstance(payload,dict) or set(payload)!={"formula"}:raise ValueError("invalid TaskSpec output")
 value=payload["formula"]
 if value is not None and not isinstance(value,str):raise ValueError("invalid formula type")
 return value
def cases_equivalent(actual,expected):
 if actual is None or expected is None:return actual==expected,None
 a,b=Formula(actual,VOCAB),Formula(expected,VOCAB)
 names=sorted(set(re.findall(r"[a-z_]+",actual+" "+expected)))
 symbols=[set(c) for size in range(len(names)+1) for c in itertools.combinations(names,size)]
 q=[(a.initial,b.initial,[])];seen=set()
 for x,y,witness in q:
  if (x,y) in seen:continue
  seen.add((x,y))
  for lab in symbols:
   nx,ny=progress(x,lab),progress(y,lab)
   t=[*witness,lab]
   if accepting(nx)!=accepting(ny):
    return False,[sorted(v) for v in t]
   if (nx,ny) not in seen:q.append((nx,ny,t))
 return True,None
def explicit_move(text):
 t=re.sub(r"\s+","",unicodedata.normalize("NFKC",text)).rstrip("。.!！")
 return bool(re.fullmatch(r"(?:前に|前へ|前方へ)(?:50(?:センチ(?:メートル)?|cm)|0\.50?(?:m|メートル))(?:だけ)?(?:進んで|前進して)(?:ください)?",t))
