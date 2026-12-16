import hashlib,json,tarfile
from ops import ROOT,BASE,run,clean_env,evidence
commit='59b716523f1ba73be12a9f0f51eb4c072b7fa523'
archive=ROOT/'downloads/llama-59b7165.tar.gz'
with tarfile.open(archive) as t:assert t.pax_headers.get('comment')==commit,t.pax_headers
source=ROOT/'workspaces'/('llama.cpp-'+commit);prefix=ROOT/'prefix/vulkan'
env=clean_env();env['PATH']=str(prefix/'usr/bin')+':'+env['PATH'];env['LD_LIBRARY_PATH']=str(prefix/'usr/lib/x86_64-linux-gnu')
flags=['-DCMAKE_BUILD_TYPE=Release','-DGGML_VULKAN=ON','-DLLAMA_CURL=OFF','-DLLAMA_BUILD_TESTS=OFF','-DLLAMA_BUILD_EXAMPLES=OFF',
    '-DCMAKE_PREFIX_PATH='+str(prefix/'usr'),'-DVulkan_INCLUDE_DIR='+str(prefix/'usr/include'),
    '-DVulkan_LIBRARY='+str(prefix/'usr/lib/x86_64-linux-gnu/libvulkan.so'),'-DVulkan_GLSLC_EXECUTABLE='+str(prefix/'usr/bin/glslc'),
    '-DSPIRV-Headers_DIR='+str(prefix/'usr/share/cmake/SPIRV-Headers'),'-DBUILD_SHARED_LIBS=ON']
(evidence('L15')/'source_build.json').write_text(json.dumps(dict(commit=commit,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
    source='https://github.com/ggml-org/llama.cpp/tree/'+commit,license_sha256=hashlib.sha256((source/'LICENSE').read_bytes()).hexdigest(),flags=flags),indent=2))
run('L15','configure',[BASE/'bin/cmake','-S',source,'-B',source/'build-vulkan',*flags],env=env)
run('L15','build',[BASE/'bin/cmake','--build',source/'build-vulkan','--target','llama-server','--parallel','2'],env=env,timeout=1800)
run('L15','help',[source/'build-vulkan/bin/llama-server','--help'],env=env)
run('L15','ldd',['ldd',source/'build-vulkan/bin/llama-server'],env=env)
