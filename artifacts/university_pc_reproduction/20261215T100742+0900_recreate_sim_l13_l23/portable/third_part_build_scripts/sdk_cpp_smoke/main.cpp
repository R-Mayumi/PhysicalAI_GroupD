#include <unitree/robot/channel/channel_publisher.hpp>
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
  std::cout<<"SDK C++ received="<<count.load()<<" domain=1 interface=lo\n";
  return count>=3?0:1;
}
