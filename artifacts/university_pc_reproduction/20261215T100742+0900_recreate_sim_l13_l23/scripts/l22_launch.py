from ops import ROOT,ACTION,BASE,run
run('L22','implementation_freeze',['sha256sum','--strict','-c',ROOT/'evidence/L22/NATIVE_IMPLEMENTATION_FREEZE.sha256'],cwd=ROOT)
code,so,se=run('L22','original_debug_entry',['bash',ACTION/'evidence/A03_R06/implementation/run_trial.sh','p02-01','debug'],timeout=180,required=False,trial='entry-01')
print(so[-2500:]);print(se[-2000:]);raise SystemExit(code)
