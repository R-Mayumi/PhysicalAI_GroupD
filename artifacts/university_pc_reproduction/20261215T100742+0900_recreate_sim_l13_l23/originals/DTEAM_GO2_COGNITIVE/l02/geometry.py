"""Go2-specific geometry and contract projection for one flat scene."""
def geometry(x):
    start=x["robot"]
    r=max(.48,x["radius_m"])+.06
    lo=[start[0]-r,start[1]-.10-r]
    hi=[start[0]+.53+r,start[1]+.10+r]
    known=bool(x["available"])
    box=x["box"]
    hs=x["half_size"]
    hit=all(lo[k]<=box[k]+hs[k] and hi[k]>=box[k]-hs[k] for k in (0,1)) if known else None
    return dict(source="same-session MuJoCo collision geometry; conservative planar AABB",
                intersects=hit,minimum_xy_m=lo,maximum_xy_m=hi,robot_radius_plus_margin_m=r,
                max_world_x_displacement_m=.53,max_lateral_deviation_m=.10,box_center_m=box,
                box_half_size_m=hs,known=known,
                sensor=dict(source="MuJoCo rangefinder",front_hit_m=None if x["center_range_m"]<0 else x["center_range_m"]),
                scope="flat plane, one axis-aligned box; envelope from current collision reach + 0.06 m; no unmodelled objects in this scene")

def world(x):
    a=dict(schema_version="1.0",timestamp_ns=x["timestamp_ns"],clock="system",frame_id="odom")
    p=x["robot"];v=x["velocity"]
    robot=dict(a,pose=dict(x_m=p[0],y_m=p[1],yaw_rad=x["rpy"][2]),
               velocity=dict(vx_mps=v[0],vy_mps=v[1],yaw_rate_radps=v[2]),
               mode="OBSERVED",error_code=None,valid=True)
    boxes=[]
    if x["available"]:
        boxes=[dict(a,source="MuJoCo geometry",label="box",confidence=1,valid=True,
                    bbox_px=None,position_m=dict(zip("xyz",x["box"])))]
    return dict(a,robot_state=robot,objects=boxes,obstacles=boxes,valid=bool(x["available"]))
