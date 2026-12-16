import difflib,hashlib,json
from ops import ROOT,BASE,run,clean_env,evidence
commit='59b716523f1ba73be12a9f0f51eb4c072b7fa523'
source=ROOT/'workspaces'/('llama.cpp-'+commit);path=source/'cmake/build-info.cmake'
before=path.read_text();after=before+'''\n# Native source archive: its verified PAX commit must override any parent repository.\nif(DEFINED LLAMA_SOURCE_ARCHIVE_COMMIT)\n    set(BUILD_COMMIT "${LLAMA_SOURCE_ARCHIVE_COMMIT}")\n    set(BUILD_NUMBER 0) # Source archives do not contain a revision count.\nendif()\n'''
path.write_text(after)
(ROOT/'patches/llama_archive_build_metadata.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/cmake/build-info.cmake',tofile='b/cmake/build-info.cmake')))
env=clean_env();env['PATH']=str(ROOT/'prefix/vulkan/usr/bin')+':'+env['PATH'];env['LD_LIBRARY_PATH']=str(ROOT/'prefix/vulkan/usr/lib/x86_64-linux-gnu')
run('L15','metadata_configure',[BASE/'bin/cmake','-S',source,'-B',source/'build-vulkan','-DLLAMA_SOURCE_ARCHIVE_COMMIT='+commit],env=env)
run('L15','metadata_rebuild',[BASE/'bin/cmake','--build',source/'build-vulkan','--target','llama-server','--parallel','2'],env=env,timeout=400)
run('L15','metadata_version',[source/'build-vulkan/bin/llama-server','--version'],env=env)
