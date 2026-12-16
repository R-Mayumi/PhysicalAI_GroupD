param([ValidatePattern('^[A-Za-z0-9][A-Za-z0-9.-]{0,63}$')][string]$Session=('verify-'+[guid]::NewGuid().ToString('N').Substring(0,12)))
& (Join-Path $PSScriptRoot 'PROTOTYPE_START.ps1') -Mode verify -Session $Session
exit $LASTEXITCODE
