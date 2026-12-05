// Scaled variants of MuJoCo's nut/bolt SDF plugins.
// Shape formulas adapted from google-deepmind/mujoco/plugin/sdf/{nut,bolt}.cc
// Copyright 2022 DeepMind Technologies Limited; Apache-2.0.
#include <mujoco/mujoco.h>
#include <mujoco/mjplugin.h>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>

namespace {
constexpr double pi = 3.14159265358979323846;
struct Shape { double radius, scale; };
const char* const attributes[] = {"radius", "scale"};
double shape(int kind, const double* point, double radius, double scale) {
  const double x=point[0]/scale, y=point[1]/scale, z=point[2]/scale;
  const double r=std::hypot(x,y)-radius, sq=std::sqrt(.5);
  const double a=std::atan2(y,x);
  const double phase=z*12-a/(2*pi);
  const double tri=std::abs(phase-std::floor(phase)-.5);
  const double thread=(r-tri/12)*sq, cone=(z-r)*sq;
  const double angle=-std::floor(a*3/pi+.5)*pi/3;
  const double hx=std::cos(angle)*x-std::sin(angle)*y;
  const double head=std::max({hx-.5,std::abs(z+.25)-.25,(z+r-.22)*sq});
  if (kind==0) {
    double hole=std::max(thread,-cone-.5*sq);
    hole=std::min(hole,-cone-.05*sq);
    return scale*std::max(head,-hole);
  }
  double bolt=std::max(thread, std::abs(z+.5)-.5);
  bolt=std::max(bolt,-cone-sq);
  return scale*std::min(bolt,head);
}
template<int Kind> void register_shape(const char* name) {
  mjpPlugin p; mjp_defaultPlugin(&p);
  p.name=name; p.capabilityflags=mjPLUGIN_SDF;
  p.nattribute=2; p.attributes=attributes;
  p.nstate=[](const mjModel*, int){return 0;};
  p.init=[](const mjModel* m,mjData* d,int id){
    const char* r=mj_getPluginConfig(m,id,"radius");
    const char* s=mj_getPluginConfig(m,id,"scale");
    auto* v=new Shape{r&&*r?std::atof(r):(Kind==0?.26:.255),s&&*s?std::atof(s):.04};
    if(v->scale<=0 || v->radius<=0){delete v; return -1;}
    d->plugin_data[id]=reinterpret_cast<uintptr_t>(v); return 0;
  };
  p.destroy=[](mjData* d,int id){delete reinterpret_cast<Shape*>(d->plugin_data[id]);};
  p.copy=[](mjData* dst,const mjModel*,const mjData* src,int id){
    *reinterpret_cast<Shape*>(dst->plugin_data[id])=*reinterpret_cast<const Shape*>(src->plugin_data[id]);
  };
  p.reset=[](const mjModel*,mjtNum*,void*,int){};
  p.compute=[](const mjModel*,mjData*,int,int){};
  p.sdf_distance=[](const mjtNum* x,const mjData* d,int id){
    auto* v=reinterpret_cast<const Shape*>(d->plugin_data[id]); return shape(Kind,x,v->radius,v->scale);
  };
  p.sdf_gradient=[](mjtNum* g,const mjtNum* x,const mjData* d,int id){
    auto* v=reinterpret_cast<const Shape*>(d->plugin_data[id]);
    const double eps=v->scale*1e-4;
    for(int k=0;k<3;++k){
      double a[3]={x[0],x[1],x[2]}, b[3]={x[0],x[1],x[2]}; a[k]+=eps; b[k]-=eps;
      g[k]=(shape(Kind,a,v->radius,v->scale)-shape(Kind,b,v->radius,v->scale))/(2*eps);
    }
  };
  p.sdf_staticdistance=[](const mjtNum* x,const mjtNum* a){return shape(Kind,x,a[0],a[1]);};
  p.sdf_attribute=[](mjtNum* a,const char** names,const char** values){
    a[0]=Kind==0?.26:.255; a[1]=.04;
    for(int i=0;i<2;++i) if(names[i]&&values[i]&&*values[i]){
      if(!std::strcmp(names[i],"radius"))a[0]=std::atof(values[i]);
      if(!std::strcmp(names[i],"scale"))a[1]=std::atof(values[i]);
    }
  };
  p.sdf_aabb=[](mjtNum* b,const mjtNum* a){
    b[0]=b[1]=0; b[2]=-.5*a[1]; b[3]=b[4]=.6*a[1]; b[5]=.55*a[1];
  };
  mjp_registerPlugin(&p);
}
}
extern "C" double threaded_distance(int kind,const double* x,double radius,double scale){return shape(kind,x,radius,scale);}
mjPLUGIN_LIB_INIT(register_threaded_plugins) {
  register_shape<0>("practice.nut"); register_shape<1>("practice.bolt");
}
