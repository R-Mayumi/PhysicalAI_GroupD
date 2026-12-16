from ops import ROOT, STANDARD, UNDERLAY, run, clean_env
p=ROOT/'scripts/sdk_cpp_smoke';p.mkdir()
sdk=STANDARD/'upstream/unitree_sdk2'
(p/'CMakeLists.txt').write_text('''cmake_minimum_required(VERSION 3.16)
project(sdk_cpp_smoke CXX)
set(CMAKE_CXX_STANDARD 17)
find_package(unitree_sdk2 REQUIRED)
add_executable(sdk_cpp_smoke main.cpp "'''+str(sdk/'example/helloworld/HelloWorldData.cpp')+'''")
target_include_directories(sdk_cpp_smoke PRIVATE "'''+str(sdk/'example/helloworld')+'''")
target_link_libraries(sdk_cpp_smoke unitree_sdk2)
''')
(p/'main.cpp').write_text('''#include <unitree/robot/channel/channel_publisher.hpp>
#include <unitree/robot/channel/channel_subscriber.hpp>
#include "HelloWorldData.hpp"
#include <atomic>
#include <chrono>
#include <iostream>
#include <thread>
int main(){
  unitree::robot::ChannelFactory::Instance()->Init(1,"lo");
  std::atomic<int> count{0};
  unitree::robot::ChannelSubscriber<HelloWorldData::Msg> sub("sim_to_real_l05_hello");
  sub.InitChannel([&](const void* p){const auto& m=*static_cast<const HelloWorldData::Msg*>(p);
    if(m.userID()==42 && m.message()=="local SDK link and transport")++count;});
  unitree::robot::ChannelPublisher<HelloWorldData::Msg> pub("sim_to_real_l05_hello");
  pub.InitChannel();
  for(int n=0;n<50 && count<3;n++){
    pub.Write(HelloWorldData::Msg(42,"local SDK link and transport"));
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
  }
  sub.CloseChannel();pub.CloseChannel();
  std::cout<<"SDK C++ received="<<count<<" domain=1 interface=lo\\n";
  return count>=3?0:1;
}
''')
env=clean_env()
cmake=UNDERLAY/'bin/cmake'
run('l05_cpp_smoke_configure',[cmake,'-S',p,'-B',ROOT/'build/sdk_cpp_smoke',
    '-DCMAKE_PREFIX_PATH='+str(STANDARD/'r9_sdk2')],env=env)
run('l05_cpp_smoke_build',[cmake,'--build',ROOT/'build/sdk_cpp_smoke','--parallel','2'],env=env)
run('l05_cpp_smoke_elf',['readelf','-d',ROOT/'build/sdk_cpp_smoke/sdk_cpp_smoke'],env=env)
