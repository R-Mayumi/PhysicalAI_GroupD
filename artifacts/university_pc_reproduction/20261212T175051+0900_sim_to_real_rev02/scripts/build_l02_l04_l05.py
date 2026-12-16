"""Independent local prefixes; stages chosen with --stage."""
import json
import os
from pathlib import Path
import sys
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env, clean_env, status

stage=sys.argv[1]
cmake=UNDERLAY/'bin/cmake'
env=ros_env()
env.update(CC='/usr/bin/gcc',CXX='/usr/bin/g++',MAKEFLAGS='-j2',CMAKE_BUILD_PARALLEL_LEVEL='2')

if stage=='sdk':
    source=STANDARD/'upstream/unitree_sdk2'
    build=ROOT/'build/sdk2'
    run('l05_sdk_configure',[cmake,'-S',source,'-B',build,'-DBUILD_EXAMPLES=OFF','-DCMAKE_BUILD_TYPE=Release',
        '-DCMAKE_INSTALL_PREFIX='+str(STANDARD/'r9_sdk2')],env=env)
    run('l05_sdk_build',[cmake,'--build',build,'--parallel','2'],env=env,timeout=180)
    run('l05_sdk_install',[cmake,'--install',build],env=env)
    status('L05','進行中','固定SDKのconfigure/build/install成功。配布ライブラリ配置。C++実リンクと隔離通信を検証する。')
elif stage=='glfw':
    target=ROOT/'prefix/glfw'
    for i,p in enumerate(sorted((ROOT/'downloads').glob('libglfw3*.deb'))):
        run(f'l02_glfw_extract_{i}',['dpkg-deb','-x',p,target])
    run('l02_glfw_runtime_deps',['ldd',target/'usr/lib/x86_64-linux-gnu/libglfw.so.3'],env=env)
    source=ROOT/'scripts/cxx_deps_smoke';source.mkdir()
    (source/'CMakeLists.txt').write_text('''cmake_minimum_required(VERSION 3.16)
project(cxx_deps_smoke CXX)
set(CMAKE_CXX_STANDARD 17)
find_package(glfw3 3.3.6 REQUIRED)
find_package(yaml-cpp REQUIRED)
find_package(Boost REQUIRED COMPONENTS program_options)
find_package(fmt REQUIRED)
find_package(Eigen3 3.4 REQUIRED NO_MODULE)
add_executable(cxx_deps_smoke main.cpp)
target_link_libraries(cxx_deps_smoke glfw yaml-cpp Boost::program_options fmt::fmt Eigen3::Eigen)
''')
    (source/'main.cpp').write_text('''#include <GLFW/glfw3.h>
#include <yaml-cpp/yaml.h>
#include <boost/program_options.hpp>
#include <fmt/core.h>
#include <Eigen/Core>
#include <iostream>
int main(){int a,b,c;glfwGetVersion(&a,&b,&c);auto y=YAML::Load("v: 3");
boost::program_options::options_description d("smoke");d.add_options()("test","test");
Eigen::Vector3d v(1,2,3);std::cout<<fmt::format("GLFW {}.{}.{} yaml={} norm={}\\n",a,b,c,y["v"].as<int>(),v.norm());
return a==3&&b==3&&c==6&&y["v"].as<int>()==3?0:1;}
''')
    prefix=str(target/'usr')+';'+str(UNDERLAY)
    run('l02_cxx_deps_configure',[cmake,'-S',source,'-B',ROOT/'build/cxx_deps_smoke','-DCMAKE_PREFIX_PATH='+prefix],env=env)
    run('l02_cxx_deps_build',[cmake,'--build',ROOT/'build/cxx_deps_smoke','--parallel','2'],env=env)
    env['LD_LIBRARY_PATH']=str(target/'usr/lib/x86_64-linux-gnu')+':'+str(UNDERLAY/'lib')
    run('l02_cxx_deps_run',[ROOT/'build/cxx_deps_smoke/cxx_deps_smoke'],env=env)
    status('L02','PASS','Python固定依存・pip check成功。GLFW3.3.6/yaml-cpp0.7/Boost1.78/fmt9.1/Eigen3.4をCMake検出し実compile/link/run成功。')
elif stage=='messages':
    generated=ROOT/'prefix/rosidl'
    run('l04_generator_build',[UNDERLAY/'bin/python','-B','-m','colcon','--log-base',ROOT/'log/rosidl','build',
        '--base-paths',ROOT/'dependency_sources/rosidl_dds','--build-base',ROOT/'build/rosidl',
        '--install-base',generated,'--merge-install','--executor','sequential','--event-handlers','console_cohesion+',
        '--cmake-args','-DBUILD_TESTING=OFF','-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python'),
        '-DPYTHON_EXECUTABLE='+str(UNDERLAY/'bin/python')],env=env,timeout=240)
    env['AMENT_PREFIX_PATH']=str(generated)+':'+str(UNDERLAY)
    env['CMAKE_PREFIX_PATH']=str(generated)+':'+str(UNDERLAY)
    env['PYTHONPATH']=str(generated/'lib/python3.10/site-packages')
    source=STANDARD/'upstream/unitree_ros2/cyclonedds_ws'
    run('l04_unitree_messages_build',[UNDERLAY/'bin/python','-B','-m','colcon','--log-base',ROOT/'log/messages','build',
        '--base-paths',source/'src','--packages-select','unitree_api','unitree_go','unitree_hg',
        '--build-base',ROOT/'build/messages','--install-base',ROOT/'prefix/messages',
        '--merge-install','--executor','sequential','--event-handlers','console_cohesion+',
        '--cmake-args','-DBUILD_TESTING=OFF','-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python'),
        '-DPYTHON_EXECUTABLE='+str(UNDERLAY/'bin/python')],env=env,timeout=900)
    status('L04','進行中','公式rosidl_generator_dds_idl0.8.1と固定Unitree型のビルド成功。型・serialize・隔離送受信を検証する。')
