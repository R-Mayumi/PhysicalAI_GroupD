"""Conservative geometric envelope for the identified fixed Go2 model and scene."""
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

Z_MIN = .370
from g05_config import MAX_DISTANCE_M as MAX_FORWARD
MAX_LATERAL = .100
STOP_MARGIN = .020
CONTACT_MARGIN = .001

def vec(element,name):
    return tuple(map(float,element.get(name).split()))

def radius(model):
    root = ET.parse(model).getroot()
    base = root.find("./worldbody/body[@name='base_link']")
    imu = vec(base.find("site[@name='imu']"),"pos")
    knee_min = abs(vec(root.find(".//default[@class='knee']/joint"),"range")[1])
    foot = root.find(".//default[@class='foot']/geom")
    foot_x, _, foot_z = vec(foot,"pos")
    assert knee_min >= .83776 and (foot_x,foot_z)==(-.002,-.213)
    assert all(vec(leg,"pos") in ((.1934,.0465,0),(.1934,-.0465,0),(-.1934,.0465,0),(-.1934,-.0465,0))
               and len(leg.findall("body"))==1
               and abs(vec(leg.find("body"),"pos")[1])==.0955
               and vec(leg.find("body/body"),"pos")== (0,0,-.213)
               for leg in base.findall("body"))
    assert len(base.findall("body"))==4
    # Bound the two equal links with knee flexion >= .82 rad, including .01776 rad allowance.
    # The knee-plane radius also bounds the calf cylinders (checked separately below).
    flex=.82
    upper=.213
    reach=2*upper*math.cos(flex/2)+abs(foot_x)
    caps=[]
    for leg in base.findall("body"):
        thigh=leg.find("body")
        thigh_shape=thigh.find("geom[@class='collision']")
        assert math.dist((0,0,0),vec(thigh_shape,"pos"))+math.hypot(*vec(thigh_shape,"size"))<reach
        for geom in thigh.find("body").findall("geom[@class='collision']"):
            x,y,z=vec(geom,"pos")
            assert y==0
            cap=math.sqrt(upper**2+z*z+2*upper*abs(z)*math.cos(flex))+abs(x)+math.hypot(*vec(geom,"size"))
            caps.append(cap)
    assert max(caps)<reach+vec(foot,"size")[0]
    # Max over the sagittal-plane direction with unrestricted abduction, signs and base rotation.
    step=math.pi/20000
    def radial(length):
        return max(math.hypot(.1934+length*math.cos(i*step),
                             .0465+math.hypot(.0955,length*math.sin(i*step)))
                   for i in range(10001))+length*step/2
    leg_radius=max(radial(reach)+vec(foot,"size")[0],radial(max(caps)))
    # Base and hip collision geoms fit within this same radius via sum of link offsets and sphere bounds.
    assert max(math.hypot(*vec(g,"size"))+math.hypot(*vec(g,"pos") if "pos" in g.attrib else (0,))
               for g in base.findall("geom[@class='collision']"))<leg_radius
    assert all(math.hypot(*vec(l,"pos"))+math.hypot(*vec(l.find("geom[@class='collision']"),"pos"))
               +math.hypot(*vec(l.find("geom[@class='collision']"),"size"))<leg_radius for l in base.findall("body"))
    return leg_radius+math.hypot(*imu)+CONTACT_MARGIN

def boxes(scene):
    world = ET.parse(scene).getroot().find("worldbody")
    assert world is not None and not world.findall("body")
    geoms=world.findall("geom")
    obstacles=[g for g in geoms if g.get("type")!="plane"]
    assert len(geoms)==len(obstacles)+1 and obstacles
    result=[]
    for box in obstacles:
        assert box.get("type")=="box" and vec(box,"quat")== (1,0,0,0)
        x,y,z=vec(box,"pos")
        hx,hy,hz=vec(box,"size")
        result.append((x-hx,y-hy,y+hy,z+hz))
    return result

def corridor(obstacles,r,x0,y0,current_x,current_y):
    results=[]
    for left,low_y,high_y,top in obstacles:
        dz=max(0,Z_MIN-top-CONTACT_MARGIN)
        reach=math.sqrt(max(0,r*r-dz*dz))
        xmax=max(x0+MAX_FORWARD,current_x)+STOP_MARGIN+reach
        results.append(dict(box_min_world_x_m=left,box_y_m=[low_y,high_y],box_top_world_z_m=top,
                            envelope_max_world_x_m=xmax,x_separation_m=left-xmax,
                            envelope_world_y_m=[min(current_y,y0-MAX_LATERAL)-reach-STOP_MARGIN,
                                                max(current_y,y0+MAX_LATERAL)+reach+STOP_MARGIN]))
    return results

if __name__=="__main__":
    import json
    model,scene=map(Path,sys.argv[1:3])
    r=radius(model)
    x,y=map(float,sys.argv[3:5])
    print(json.dumps(dict(imu_collision_radius_m=r,z_min_m=Z_MIN,max_forward_m=MAX_FORWARD,
                          max_y_m=MAX_LATERAL,stop_margin_m=STOP_MARGIN,
                          boxes=corridor(boxes(scene),r,x,y,x,y)),indent=2))
