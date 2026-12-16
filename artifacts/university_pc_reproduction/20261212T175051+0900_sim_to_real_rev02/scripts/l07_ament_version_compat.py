"""Fix version-header default build dependency in a local copy of old ament helper."""
import difflib
import shutil
from ops import ROOT, UNDERLAY, run
source=UNDERLAY/'share/ament_cmake_gen_version_h'
dest=ROOT/'prefix/control_deps/share/ament_cmake_gen_version_h'
shutil.copytree(source,dest)
path=dest/'cmake/ament_generate_version_header.cmake'
before=path.read_text()
old='add_custom_target("ament_generate_version_header__${target}"\n'
assert old in before
after=before.replace(old,'add_custom_target("ament_generate_version_header__${target}" ALL\n')
path.write_text(after)
(ROOT/'patches/l07_ament_version_header_all.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
    fromfile='ament_cmake_gen_version_h/cmake/ament_generate_version_header.cmake',
    tofile='local_control_deps/ament_cmake_gen_version_h/cmake/ament_generate_version_header.cmake')))
