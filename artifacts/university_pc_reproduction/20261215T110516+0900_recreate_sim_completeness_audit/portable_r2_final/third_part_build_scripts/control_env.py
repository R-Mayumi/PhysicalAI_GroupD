from ops import ROOT, STANDARD, UNDERLAY, ros_env

def build_env():
    env=ros_env()
    prefixes=[ROOT/'prefix/controls',ROOT/'prefix/control_deps',ROOT/'prefix/messages',ROOT/'prefix/rosidl',UNDERLAY]
    env['PATH']=':'.join(str(p/'bin') for p in prefixes[:2])+':'+env['PATH']
    env['AMENT_PREFIX_PATH']=':'.join(map(str,prefixes))
    env['CMAKE_PREFIX_PATH']=':'.join(map(str,[STANDARD/'r9_sdk2',*prefixes,ROOT/'prefix/native_dev/usr']))
    env['PYTHONPATH']=':'.join(map(str,[ROOT/'prefix/python_deps',*[p/'lib/python3.10/site-packages' for p in prefixes[:-1]]]))
    env['LD_LIBRARY_PATH']=':'.join(map(str,[*[p/'lib' for p in prefixes[:-1]],ROOT/'prefix/native_dev/usr/lib/x86_64-linux-gnu',UNDERLAY/'lib']))
    env.update(MAKEFLAGS='-j2',CMAKE_BUILD_PARALLEL_LEVEL='2',CC='/usr/bin/gcc',CXX='/usr/bin/g++')
    return env

def cmake_args():
    return ['-DBUILD_TESTING=OFF','-DCMAKE_BUILD_TYPE=Release','-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python'),
        '-DPYTHON_EXECUTABLE='+str(UNDERLAY/'bin/python'),
        '-DCMAKE_CXX_FLAGS=-I'+str(ROOT/'prefix/native_dev/usr/include'),
        '-DCMAKE_SHARED_LINKER_FLAGS=-L'+str(ROOT/'prefix/native_dev/usr/lib/x86_64-linux-gnu')]
