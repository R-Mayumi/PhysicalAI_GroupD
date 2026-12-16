import shutil
from ops import ROOT, STANDARD, UNDERLAY, run, clean_env
source=ROOT/'scripts/sdk_cpp_smoke/main.cpp'
shutil.copy2(source,ROOT/'evidence/l05_cpp_smoke_main_attempt01.cpp')
text=source.read_text().replace('<<count<<','<<count.load()<<')
source.write_text(text)
env=clean_env()
run('l05_cpp_smoke_build_retry01',[UNDERLAY/'bin/cmake','--build',ROOT/'build/sdk_cpp_smoke','--parallel','2'],env=env)
run('l05_cpp_smoke_elf_retry01',['readelf','-d',ROOT/'build/sdk_cpp_smoke/sdk_cpp_smoke'],env=env)
