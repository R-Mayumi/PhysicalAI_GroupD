"""Restricted LTLf with deterministic residual DFA and an independent evaluator."""
from collections import deque
import re

def neg(x):
 return (not x) if isinstance(x,bool) else ("!",x)
def conj(*items):
 result=set()
 for item in items:
  if item is False:return False
  if item is True:continue
  if item[0]=="&":result.update(item[1:])
  else:result.add(item)
 if not result:return True
 if len(result)==1:return next(iter(result))
 return ("&",*sorted(result,key=repr))
def derivative(f,label):
 if isinstance(f,bool):return f
 op,*body=f
 if op=="atom":return body[0] in label
 if op=="!":return neg(derivative(body[0],label))
 if op=="&":return conj(*(derivative(x,label) for x in body))
 d=progress(body[0],label)
 if op=="G":return conj(d,f)
 return True if d is True else f if d is False else ("|",d,f)
def progress(f,label):
 if isinstance(f,tuple) and f[0]=="|":
  values=set()
  for item in f[1:]:
   v=progress(item,label)
   if v is True:return True
   if v is False:continue
   if v[0]=="|":values.update(v[1:])
   else:values.add(v)
  if not values:return False
  if len(values)==1:return next(iter(values))
  return ("|",*sorted(values,key=repr))
 if isinstance(f,tuple) and f[0]=="&":return conj(*(progress(x,label) for x in f[1:]))
 return derivative(f,label)
def accepting(f):
 if isinstance(f,bool):return f
 op,*body=f
 if op=="!":return not accepting(body[0])
 if op=="&":return all(map(accepting,body))
 if op=="|":return any(map(accepting,body))
 return op=="G"
class Formula:
 def __init__(self,text,vocab):
  self.text=text
  tokens=re.findall(r"[A-Za-z_][A-Za-z_0-9]*|[()!&]|[^\s]",text)
  self.tokens=deque(tokens)
  self.initial=self.parse(vocab)
  if self.tokens:raise ValueError("unconsumed formula input")
 def parse(self,vocab):
  f=self.term(vocab)
  while self.tokens and self.tokens[0] in ("&","AND"):
   self.tokens.popleft();f=conj(f,self.term(vocab))
  return f
 def term(self,vocab):
  if not self.tokens:raise ValueError("missing operand")
  tok=self.tokens.popleft()
  if tok=="(":
   result=self.parse(vocab)
   if not self.tokens or self.tokens.popleft()!=")":raise ValueError("missing )")
   return result
  if tok in ("F","G"):return (tok,self.term(vocab))
  if tok=="!":
   a=self.term(vocab)
   if not isinstance(a,tuple) or a[0]!="atom":raise ValueError("negation supports atomic propositions")
   return neg(a)
  if tok not in vocab:raise ValueError("unknown proposition "+tok)
  return ("atom",tok)
 def truth(self,trace):
  if not trace:raise ValueError("empty physical trace")
  def ev(f,i):
   if isinstance(f,bool):return f
   op,*body=f
   if op=="atom":return body[0] in trace[i]
   if op=="!":return not ev(body[0],i)
   if op=="&":return all(ev(x,i) for x in body)
   fn=any if op=="F" else all
   return fn(ev(body[0],j) for j in range(i,len(trace)))
  return ev(self.initial,0)

def route(start,residual,edges,labels):
 """BFS in the synchronous product, including zero-step acceptance."""
 initial=(start,residual)
 previous={initial:None}; q=deque([initial])
 while q:
  state=q.popleft()
  if accepting(state[1]):
   path=[]
   while previous[state] is not None:
    old,event=previous[state]
    path.append((event,state[0]));state=old
   return list(reversed(path))
  for event,target in edges(state[0]):
   next_state=(target,progress(state[1],labels(target)))
   if next_state[1] is not False and next_state not in previous:
    previous[next_state]=(state,event);q.append(next_state)
 return None
