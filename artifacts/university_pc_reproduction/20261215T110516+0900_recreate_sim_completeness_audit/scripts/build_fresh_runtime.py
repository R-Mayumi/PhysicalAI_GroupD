from audit_ops import *
# Only rebuild the new fourth-part observer and local inference executable.
# The existing third part stays read-only; no Simulator or Controller is started.
run('fresh_llama_build',['/usr/bin/python3','-B',CANDIDATE/'scripts/l15_build.py'],timeout=1800)
run('fresh_llama_metadata',['/usr/bin/python3','-B',CANDIDATE/'scripts/l15_build_metadata.py'],timeout=400)
run('fresh_observer_build',['/usr/bin/python3','-B',CANDIDATE/'scripts/l16_build.py'],timeout=900)
