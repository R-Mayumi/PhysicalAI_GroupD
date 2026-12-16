from ops import ROOT, UNDERLAY, run, ros_env, status
env=ros_env();cmake=UNDERLAY/'bin/cmake'
run('l02_cxx_deps_build_retry01',[cmake,'--build',ROOT/'build/cxx_deps_smoke','--parallel','2'],env=env)
env['LD_LIBRARY_PATH']=str(ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu')+':'+str(UNDERLAY/'lib')
run('l02_cxx_deps_run_retry01',[ROOT/'build/cxx_deps_smoke/cxx_deps_smoke'],env=env)
status('L02','PASS','固定Python依存・pip check成功。GLFW3.3.6/yaml-cpp0.7/Boost1.78/fmt9.1/Eigen3.4を実compile/link/run。GL開発headerも独立prefixへ配置。')
