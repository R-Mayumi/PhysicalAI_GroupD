"""Fallback DFA compiler for the classroom notebook's enumerated label alphabet."""
from dataclasses import dataclass
from sympy import And,Not,Symbol
from formal import Formula,accepting,progress

@dataclass
class FiniteDFA:
 initial_state:int
 accepting_states:set
 states:set
 transitions:list
 def get_transitions(self):return self.transitions

def classroom_dfa(text,alphabet):
 vocabulary=set().union(*alphabet)
 formula=Formula(text,vocabulary)
 symbols={k:Symbol(k) for k in vocabulary}
 states=[formula.initial];seen=set(states); edges={}
 for state in states:
  edges[state]=[progress(state,lab) for lab in alphabet]
  for target in edges[state]:
   if target not in seen:seen.add(target);states.append(target)
 groups={state:int(accepting(state)) for state in states}
 while True:
  classes={};updated={}
  for state in states:
   key=accepting(state),tuple(groups[q] for q in edges[state])
   updated[state]=classes.setdefault(key,len(classes))
  if len(set(groups.values()))==len(classes):
   groups=updated;break
  groups=updated
 representatives={groups[q]:q for q in states}
 arcs=[]
 for index,q in representatives.items():
  for label,dest in zip(alphabet,edges[q]):
   guard=And(*(s if name in label else Not(s) for name,s in symbols.items()))
   arcs.append((index,guard,groups[dest]))
 return FiniteDFA(groups[formula.initial],{i for i,q in representatives.items() if accepting(q)},
                  set(representatives),arcs)
