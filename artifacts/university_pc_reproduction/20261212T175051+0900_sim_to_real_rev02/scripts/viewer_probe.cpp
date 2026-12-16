#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>
#include "lodepng.h"

std::string title(Display* d, Window w) {
  char* name=nullptr;std::string out;
  if(XFetchName(d,w,&name)&&name){out=name;XFree(name);}return out;
}
unsigned long property(Display* d, Window w, const char* name) {
  Atom type;int format;unsigned long n,left;unsigned char* data=nullptr;
  if(XGetWindowProperty(d,w,XInternAtom(d,name,False),0,1,False,XA_CARDINAL,
       &type,&format,&n,&left,&data)!=Success||!data)return 0;
  auto out=n?*reinterpret_cast<unsigned long*>(data):0;XFree(data);return out;
}
int main(int argc,char**argv){
  Display* d=XOpenDisplay(nullptr);if(!d)return 2;
  if(argc==2&&std::string(argv[1])=="list"){
    Atom type;int format;unsigned long n,left;unsigned char* data=nullptr;
    XGetWindowProperty(d,DefaultRootWindow(d),XInternAtom(d,"_NET_CLIENT_LIST",False),
      0,4096,False,XA_WINDOW,&type,&format,&n,&left,&data);
    if(data){auto windows=reinterpret_cast<unsigned long*>(data);
      for(unsigned long i=0;i<n;i++)if(title(d,windows[i]).find("MuJoCo")!=std::string::npos){
        XWindowAttributes a;if(XGetWindowAttributes(d,windows[i],&a))
          std::cout<<windows[i]<<" "<<property(d,windows[i],"_NET_WM_PID")<<" "<<a.width<<" "<<a.height<<"\n";
      }XFree(data);
    }
  }else if(argc>=3){
    Window w=std::stoul(argv[2]);if(title(d,w).find("MuJoCo")==std::string::npos)return 3;
    if(std::string(argv[1])=="resize"&&argc==5){
      XResizeWindow(d,w,std::stoul(argv[3]),std::stoul(argv[4]));XSync(d,False);
    }else if(std::string(argv[1])=="capture"&&argc==4){
      XWindowAttributes a;if(!XGetWindowAttributes(d,w,&a)||a.width<=0||a.height<=0||a.width*a.height>4000000)return 4;
      XImage* im=XGetImage(d,w,0,0,a.width,a.height,AllPlanes,ZPixmap);if(!im)return 5;
      std::vector<unsigned char> pixels(a.width*a.height*4);
      auto component=[](unsigned long pixel,unsigned long mask){
        if(!mask)return 0UL;int shift=0;while((mask&1)==0){mask>>=1;shift++;}
        return ((pixel>>shift)&mask)*255/mask;
      };
      for(int y=0;y<a.height;y++)for(int x=0;x<a.width;x++){
        auto p=XGetPixel(im,x,y);auto i=(y*a.width+x)*4;
        pixels[i]=component(p,im->red_mask);pixels[i+1]=component(p,im->green_mask);
        pixels[i+2]=component(p,im->blue_mask);pixels[i+3]=255;
      }
      auto err=lodepng::encode(argv[3],pixels,a.width,a.height);XDestroyImage(im);if(err)return 6;
      std::cout<<"Captured own MuJoCo window "<<w<<" "<<a.width<<"x"<<a.height<<"\n";
    }else return 7;
  }else return 1;
  XCloseDisplay(d);return 0;
}
