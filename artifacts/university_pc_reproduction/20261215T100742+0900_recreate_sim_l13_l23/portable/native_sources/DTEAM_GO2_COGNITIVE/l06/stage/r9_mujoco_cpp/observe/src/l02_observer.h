#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <iomanip>
#include <limits>
#include <string>

static long long l02_time(clockid_t kind) {
  timespec t{};
  clock_gettime(kind,&t);
  return t.tv_sec*1000000000LL+t.tv_nsec;
}

static void l02_sample(mjModel* m,mjData* d) {
  static const char* dest=std::getenv("L02_OBSERVATION");
  static long long last=0;
  static unsigned long long rev=0, scene_rev=0;
  static char setting='A';
  if(!dest) return;
  auto mono=l02_time(CLOCK_MONOTONIC);
  if(mono-last<50000000) return;
  last=mono;
  int body=mj_name2id(m,mjOBJ_BODY,"l01_box");
  int box=mj_name2id(m,mjOBJ_GEOM,"l01_obstacle");
  int sensor=mj_name2id(m,mjOBJ_SENSOR,"l01_front_range");
  if(body<0||box<0||sensor<0||m->body_mocapid[body]<0) return;
  int base=m->jnt_bodyid[0];
  mjtNum speed[6];
  mj_objectVelocity(m,d,mjOBJ_BODY,base,speed,0);
  std::string path(dest);
  char command{};
  std::ifstream command_file(path+".scene");
  if(command_file>>command && (command=='A'||command=='B'||command=='C'||command=='D') &&
     command!=setting && std::hypot(speed[3],speed[4])<.012) {
    setting=command;
    ++scene_rev;
    mjtNum* pos=d->mocap_pos+3*m->body_mocapid[body];
    pos[0]=.85;
    pos[1]=setting=='B'?0.0:setting=='D'?.55:2.0;
    mj_forward(m,d);
  }
  const mjtNum* xyz=d->xpos+3*base;
  const mjtNum* rot=d->xmat+9*base;
  const mjtNum* b=d->geom_xpos+3*box;
  const mjtNum* hs=m->geom_size+3*box;
  mjtNum robot_radius=0;
  for(int i=0;i<m->ngeom;++i) {
    int owner=m->geom_bodyid[i];
    while(owner!=0 && owner!=base) owner=m->body_parentid[owner];
    if(owner==base && (m->geom_contype[i]||m->geom_conaffinity[i])) {
      const mjtNum* center=d->geom_xpos+3*i;
      robot_radius=std::max(robot_radius,std::hypot(center[0]-xyz[0],center[1]-xyz[1])+m->geom_rbound[i]);
    }
  }
  std::ofstream out(path+".tmp");
  out<<std::setprecision(12)<<"{\"revision\":"<<++rev<<",\"scene_revision\":"<<scene_rev
    <<",\"monotonic_ns\":"<<mono<<",\"timestamp_ns\":"<<l02_time(CLOCK_REALTIME)
    <<",\"sim_time_s\":"<<d->time<<",\"available\":"<<(setting=='C'?0:1)
    <<",\"robot\":["<<xyz[0]<<','<<xyz[1]<<','<<xyz[2]<<"],\"rpy\":["
    <<std::atan2(rot[7],rot[8])<<','<<std::asin(std::max(-1.0,std::min(1.0,-rot[6])))<<','<<std::atan2(rot[3],rot[0])
    <<"],\"velocity\":["<<speed[3]<<','<<speed[4]<<','<<speed[2]<<"],\"radius_m\":"<<robot_radius
    <<",\"center_range_m\":"<<d->sensordata[m->sensor_adr[sensor]]<<",\"box\":[";
  if(setting=='C') out<<"null,null,null";
  else out<<b[0]<<','<<b[1]<<','<<b[2];
  out<<"],\"half_size\":["<<hs[0]<<','<<hs[1]<<','<<hs[2]<<"]}\n";
  out.close();
  std::rename((path+".tmp").c_str(),dest);
}
