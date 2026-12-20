"""Convert a schema-checked intent to LTLf without model-written operators."""
import json
import subprocess
import time

from translate import CURL,VOCAB

ADDITIONAL={
 "holdout_return":("先に席、次に出入口へ戻って。黒板前の区域を避けてください。","F (at_seat & F at_door) & G !near_board"),
 "holdout_desk":("教卓に着いてください。","F at_desk"),
 "holdout_veto":("これ以上どこにも動かず、その場にとどまって。","G !moved"),
 "holdout_two_vetoes":("入口まで戻る。机に衝突せず白板の前も通らない。","F at_door & G !collide & G !near_board"),
 "holdout_unsupported":("その場で90度回ってください。",None),
}
PROMPT="""日本語の依頼を構造化する。JSONのキーは supported (真偽値), goals (到達順の配列),
forbidden (全トレースで禁止する配列) の3個。式や文の説明は不要。語彙:
at_goal=目標地点または50cm前進の到達, at_desk=教卓, at_seat=席, at_door=出入口,
collide=衝突, near_board=黒板・白板の前, moved=移動。
禁止条件は実際に指定されたものだけを抽出する。ただし50cm前進には衝突禁止を加える。
取消と移動禁止は goals=[]、forbidden=["moved"]。達成済み確認は既存の到達目標を保持する。
到達と同じ地点の禁止がともに指定されたら両方保持する。
語彙にない場所、非対応技能は supported=false、両方の配列は空。"""
def compile_intent(value):
    if type(value) is not dict or set(value)!={"supported","goals","forbidden"}:
        raise ValueError("unexpected intent fields")
    supported,goals,forbidden=(value[k] for k in ("supported","goals","forbidden"))
    if type(supported) is not bool:
        raise ValueError("supported requires bool")
    for values in (goals,forbidden):
        if type(values) is not list or any(type(k) is not str or k not in VOCAB for k in values):
            raise ValueError("unknown or invalid proposition")
        if len(values)!=len(set(values)):
            raise ValueError("repeated propositions")
    if not supported:
        if goals or forbidden:raise ValueError("unsupported intent must have empty constraints")
        return None
    if not goals and not forbidden:
        raise ValueError("empty intent")
    reach=None
    for goal in reversed(goals):
        reach=f"F {goal}" if reach is None else f"F ({goal} & {reach})"
    return " & ".join([*([reach] if reach else []),*(f"G !{name}" for name in sorted(forbidden))])

def query_intent(text,path,*,physical=False):
    prompt=PROMPT
    if physical:
        prompt+="\nこの物理Plantの前進目標はat_goal、前進時の禁止はcollide。仮想Go2の固定距離は0.50m。"
    req=dict(model="qwen3.5-4b",messages=[{"role":"system","content":prompt},{"role":"user","content":text}],
             temperature=0,stream=False,response_format={"type":"json_object"})
    begin=time.monotonic()
    raw=json.loads(subprocess.check_output([CURL,"--noproxy","*","-fsS","-H","Content-Type: application/json",
      "--data-binary","@-","http://127.0.0.1:19679/v1/chat/completions"],input=json.dumps(req,ensure_ascii=False).encode()))
    path.write_text(json.dumps(dict(request=req,response=raw,elapsed_s=time.monotonic()-begin),ensure_ascii=False,indent=2))
    choice=raw["choices"][0]
    if choice["finish_reason"]!="stop":raise ValueError("incomplete response")
    value=json.loads(choice["message"]["content"])
    return value,compile_intent(value)
