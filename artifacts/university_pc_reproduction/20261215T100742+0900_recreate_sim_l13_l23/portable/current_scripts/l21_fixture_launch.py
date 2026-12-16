from ops import ROOT,ACTION,STANDARD,CONTRACT_PY,run,clean_env
run('L21','p01_original_checker',[CONTRACT_PY,'-B',ACTION/'evidence/A03_R04/implementation/check_p01.py',STANDARD,ROOT/'evidence/L21/p01-02'],trial='checks-02')
code,so,se=run('L21','fixture_original_entry',['bash',ACTION/'tests/run_isolated.sh','outer'],timeout=90,required=False,trial='fixture-entry-01')
print(so[-2500:]);print(se[-2000:]);raise SystemExit(code)
