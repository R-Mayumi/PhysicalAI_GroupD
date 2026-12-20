"""Loopback classroom demo. Computes routes from an independently authored map."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys

from formal import Formula, progress, route

FORMULA = "F (at_desk & F (at_seat & F at_door)) & G !collide & G !near_board"


def plans():
    cells = {(x,y):set() for x in range(6) for y in range(5)}
    cells[2,3] = {"at_desk"}
    cells[5,3] = {"at_seat"}
    cells[0,4] = {"at_door"}
    cells[3,4] = {"near_board"}
    cells[1,2] = {"collide"}
    start = (0,0)
    machine = Formula(FORMULA,set().union(*cells.values()))

    def search(at,residual,blocked):
        def edges(cell):
            for dx,dy in ((1,0),(0,1),(-1,0),(0,-1)):
                target=(cell[0]+dx,cell[1]+dy)
                if target in cells and target not in blocked:
                    yield ((dx,dy),target)
        return route(at,residual,edges,cells.__getitem__)

    residual=progress(machine.initial,cells[start])
    nominal=[start,*[cell for _,cell in search(start,residual,set())]]
    prefix=nominal[:3]
    event=prefix[-1]
    for cell in prefix[1:]:
        residual=progress(residual,cells[cell])
    obstacle=nominal[3]
    suffix=search(event,residual,{obstacle})
    reroute=prefix+[cell for _,cell in suffix]
    sealed=[cell for cell in cells if sum(abs(a-b) for a,b in zip(cell,event))==1]
    assert machine.truth([cells[cell] for cell in nominal])
    assert machine.truth([cells[cell] for cell in reroute]) and obstacle not in reroute[len(prefix):]
    assert search(event,residual,set(sealed)) is None
    return dict(formula=FORMULA, width=6,height=5,labels=[[cell,sorted(v)] for cell,v in cells.items()],
                nominal=nominal,disturbed=reroute,sealed=prefix,disturbance_step=len(prefix)-1,
                blocked=obstacle,sealed_cells=sealed,sealed_status="NO_ROUTE",sealed_dispatches_after_update=0,
                detached_route=len(suffix))


def main():
    data=plans()
    if sys.argv[1:]==["--check"]:
        print(json.dumps({key:data[key] for key in ("nominal","disturbed","sealed_status","sealed_dispatches_after_update")}))
        return
    html=Path(__file__).with_name("classroom.html").read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/","/state"):
                self.send_error(404)
                return
            is_state=self.path=="/state"
            payload=json.dumps(data).encode() if is_state else html
            self.send_response(200)
            self.send_header("Content-Type","application/json" if is_state else "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(payload)

    print("http://127.0.0.1:8765/ — Ctrl+C to stop",flush=True)
    try:
        with ThreadingHTTPServer(("127.0.0.1",8765),Handler) as server:
            server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__=="__main__":
    main()
