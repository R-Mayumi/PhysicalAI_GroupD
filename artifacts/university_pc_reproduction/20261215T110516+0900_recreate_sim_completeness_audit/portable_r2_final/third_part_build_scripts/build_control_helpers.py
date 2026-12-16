"""Build fixed helper dependencies into an independent merged prefix."""
import json
from pathlib import Path
from ops import ROOT, UNDERLAY, run, ros_env
prefix=ROOT/'prefix/control_deps';prefix.mkdir(exist_ok=True)
env=ros_env()
env['PATH']=str(prefix/'bin')+':'+env['PATH']
env['AMENT_PREFIX_PATH']=str(prefix)+':'+str(UNDERLAY)
env['CMAKE_PREFIX_PATH']=':'.join(str(p) for p in [prefix,UNDERLAY,ROOT/'prefix/native_dev/usr'])
env['PYTHONPATH']=':'.join(str(p) for p in [ROOT/'prefix/python_deps',prefix/'lib/python3.10/site-packages'])
env['LD_LIBRARY_PATH']=':'.join(str(p) for p in [prefix/'lib',ROOT/'prefix/native_dev/usr/lib/x86_64-linux-gnu',UNDERLAY/'lib'])
env.update(MAKEFLAGS='-j2',CMAKE_BUILD_PARALLEL_LEVEL='2')
native=ROOT/'prefix/native_dev/usr/lib/x86_64-linux-gnu'
links=[]
for name in ['cap','dw','elf']:
    p=native/('lib'+name+'.so')
    if p.is_symlink() and not p.exists():
        target=p.readlink()
        host=Path('/usr/lib/x86_64-linux-gnu')/target.name
        if not host.exists():
            candidates=sorted(Path('/usr/lib/x86_64-linux-gnu').glob('lib'+name+'.so.[0-9]'))
            assert len(candidates)==1,candidates
            host=candidates[0]
        local=p.parent/target
        assert not target.is_absolute() and '..' not in target.parts and not local.exists()
        local.symlink_to(host)
        links.append({'local':str(local),'host_runtime':str(host)})
(ROOT/'evidence/native_development_runtime_links.json').write_text(json.dumps(links,indent=2)+'\n')
src=ROOT/'dependency_sources'
cmake=UNDERLAY/'bin/cmake'
for name,source in [
 ('tcb_span',src/'cpp_polyfills/tcb_span'),('tl_expected',src/'cpp_polyfills/tl_expected'),
 ('rsl',src/'rsl'),('parameter_traits',src/'generate_parameter_library/parameter_traits'),
 ('generate_parameter_library',src/'generate_parameter_library/generate_parameter_library'),
 ('backward_ros',src/'backward_ros')]:
    build=ROOT/'build/control_helpers'/name
    run('l07_helper_'+name+'_configure',[cmake,'-S',source,'-B',build,'-DCMAKE_INSTALL_PREFIX='+str(prefix),
        '-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=OFF','-DRSL_BUILD_TESTING=OFF',
        '-DPython3_EXECUTABLE='+str(UNDERLAY/'bin/python'),
        '-DCMAKE_CXX_FLAGS=-I'+str(ROOT/'prefix/native_dev/usr/include'),
        '-DCMAKE_SHARED_LINKER_FLAGS=-L'+str(native)],env=env,timeout=120)
    run('l07_helper_'+name+'_build',[cmake,'--build',build,'--parallel','2'],env=env,timeout=240)
    run('l07_helper_'+name+'_install',[cmake,'--install',build],env=env,timeout=120)
run('l07_parameter_generator_python_install',[UNDERLAY/'bin/python','-B','-m','pip','install','--no-index',
    '--no-build-isolation','--no-deps','--no-compile','--prefix',prefix,
    src/'generate_parameter_library/generate_parameter_library_py'],env=env,timeout=120)
print('Independent control helper dependencies installed.',flush=True)
