param([Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9.-]{0,63}$')][string]$Session)
& wsl.exe -d Ubuntu-22.04 --cd / --exec /bin/bash /home/spic/DTEAM_GO2_COGNITIVE/l07/prototype_wsl.sh stop $Session
exit $LASTEXITCODE
