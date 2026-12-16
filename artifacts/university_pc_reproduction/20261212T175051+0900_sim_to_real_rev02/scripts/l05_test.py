from ops import ROOT, STANDARD, OLD, run, clean_env, status
env=clean_env();env['LD_LIBRARY_PATH']=str(STANDARD/'r9_sdk2/lib')
run('l05_cpp_transport',[ROOT/'build/sdk_cpp_smoke/sdk_cpp_smoke'],env=env,timeout=15)
run('l05_cpp_link_resolution',['ldd',ROOT/'build/sdk_cpp_smoke/sdk_cpp_smoke'],env=env)
py=OLD/'workspaces/DTEAM_GO2_STANDARD/envs/go2_sim/bin/python'
run('l05_python_transport',[py,'-B',ROOT/'scripts/l05_python_transport.py'],timeout=15)
status('L05','PASS','固定SDK C++配置・最小実リンク/実行・局所DDS送受信とPython1.0.1送受信に成功。隔離回収はl05_isolated/cleanup.json参照。')
