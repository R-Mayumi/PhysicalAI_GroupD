from ops import ROOT,ACTION,run,clean_env
(ROOT/'evidence/L21').mkdir(exist_ok=True)
env=clean_env();env['P01_RUN']='p01-02'
code,so,se=run('L21','p01_original_entry',['bash',ACTION/'evidence/A03_R04/implementation/p01.sh'],env=env,timeout=75,required=False,trial='entry-02')
print(so[-2000:]);print(se[-2000:]);raise SystemExit(code)
