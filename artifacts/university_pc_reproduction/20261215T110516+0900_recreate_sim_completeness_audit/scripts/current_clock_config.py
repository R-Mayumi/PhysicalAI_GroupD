from audit_ops import *
out=ROOT/'evidence/current_clock_configuration';out.mkdir()
status={}
for label,command in [('timedatectl',['timedatectl','show','-p','NTP','-p','NTPSynchronized','-p','CanNTP']),
 ('timesyncd',['systemctl','show','systemd-timesyncd.service','-p','ActiveState','-p','SubState','-p','ActiveEnterTimestampMonotonic','-p','ExecMainStartTimestampMonotonic'])]:
    status[label]=run('clock_'+label,command,required=False)
for path in ['/sys/devices/system/clocksource/clocksource0/current_clocksource','/sys/devices/system/clocksource/clocksource0/available_clocksource','/sys/module/hv_utils/parameters/timesync_implicit']:
    p=Path(path);status[path]=p.read_text().strip() if p.is_file() else 'not present (native Linux; no WSL Hyper-V condition adopted)'
(out/'result.json').write_text(json.dumps(dict(measured_jst=now(),configuration=status,service_or_time_changes=False,
    limitation='This post-audit observation cannot replace a missing configuration capture taken before the original P02 run.'),indent=2))
