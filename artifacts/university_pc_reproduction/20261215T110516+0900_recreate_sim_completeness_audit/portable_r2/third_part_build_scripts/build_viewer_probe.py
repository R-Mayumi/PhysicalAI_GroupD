from ops import ROOT, STANDARD, UNDERLAY, run, clean_env
lode=STANDARD/'r9_mujoco_cpp/simulate_r9/src/lodepng'
run('l11_viewer_probe_build',['g++','-std=c++17','-O2',ROOT/'scripts/viewer_probe.cpp',lode/'lodepng.cpp',
    '-I'+str(lode),'-I'+str(UNDERLAY/'include'),'-L'+str(UNDERLAY/'lib'),
    '-Wl,-rpath,'+str(UNDERLAY/'lib'),'-lX11','-o',ROOT/'scripts/viewer_probe'],env=clean_env())
