#include <GLFW/glfw3.h>
#include <yaml-cpp/yaml.h>
#include <boost/program_options.hpp>
#include <fmt/core.h>
#include <Eigen/Core>
#include <iostream>
int main(){int a,b,c;glfwGetVersion(&a,&b,&c);auto y=YAML::Load("v: 3");
boost::program_options::options_description d("smoke");d.add_options()("test","test");
Eigen::Vector3d v(1,2,3);std::cout<<fmt::format("GLFW {}.{}.{} yaml={} norm={}\n",a,b,c,y["v"].as<int>(),v.norm());
return a==3&&b==3&&c==6&&y["v"].as<int>()==3?0:1;}
