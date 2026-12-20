"""Independent reachable-product and coaccessible-state counts over actual labels."""
from collections import defaultdict,deque
import json
from pathlib import Path
from formal import Formula,accepting,progress

for name in ("grid","classroom"):
 p=Path("evidence")/name/"independent.json"
 data=json.loads(p.read_text())
 labels={tuple(c):frozenset(x) for c,x in data["labels"]}
 alphabet=tuple(sorted(set(labels.values()),key=lambda x:sorted(x)))
 start=tuple(data["nominal"][0]); goal=tuple(data["nominal"][-1])
 formula=Formula(data["formula"],set().union(*alphabet))
 origin=progress(formula.initial,labels[start])
 states=[origin]; seen={origin}; transitions={}
 for state in states:
  row=tuple(progress(state,label) for label in alphabet);transitions[state]=row
  for dest in row:
   if dest not in seen:seen.add(dest);states.append(dest)
 grouping={state:int(accepting(state)) for state in states}
 while True:
  keys={}; new={}
  for state in states:
   key=(accepting(state),*(grouping[q] for q in transitions[state]))
   new[state]=keys.setdefault(key,len(keys))
  if len(set(grouping.values()))==len(keys):
   grouping=new;break
  grouping=new
 mapped={}
 for state in states:
  mapped[grouping[state]]=tuple(grouping[q] for q in transitions[state])
 accepted={grouping[q] for q in states if accepting(q)}
 initial=start,grouping[origin]; product=[initial]; known={initial}; backwards=defaultdict(list)
 for cell,state in product:
  if name=="grid" and cell==goal:continue
  for dx,dy in ((0,-1),(-1,0),(1,0),(0,1)):
   dest=cell[0]+dx,cell[1]+dy
   if dest not in labels:continue
   target=dest,mapped[state][alphabet.index(labels[dest])]
   backwards[target].append((cell,state))
   if target not in known:known.add(target);product.append(target)
 trim=[(cell,q) for cell,q in product if q in accepted and (name=="classroom" or cell==goal)]
 good=set(trim)
 for s in trim:
  for source in backwards[s]:
   if source not in good:good.add(source);trim.append(source)
 counts=[len(labels),len(mapped),len(product),len(trim)]
 result=dict(case=name,counts=counts,reachable_dfa_states=len(states),normalized=True)
 print(json.dumps(result))
