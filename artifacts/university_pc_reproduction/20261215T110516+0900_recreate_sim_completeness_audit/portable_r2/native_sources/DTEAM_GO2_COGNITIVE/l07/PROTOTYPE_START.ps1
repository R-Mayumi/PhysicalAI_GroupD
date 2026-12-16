param(
    [ValidateSet('motion','safety','verify')][string]$Mode='motion',
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9.-]{0,63}$')][string]$Session=('prototype-'+[guid]::NewGuid().ToString('N').Substring(0,12))
)
$ErrorActionPreference='Stop'
$distro='Ubuntu-22.04'
$root='/home/spic/DTEAM_GO2_COGNITIVE'
$unc='\\wsl.localhost\Ubuntu-22.04\home\spic\DTEAM_GO2_COGNITIVE'
$wrapper="$root/l07/prototype_wsl.sh"
$folder=Join-Path $unc "evidence\L07\raw\$Session"
$bridge=Join-Path $folder 'mailbox'
$job=$null
$sessionCreated=$false
$runtimeExited=$false
$logRoot=Join-Path 'C:\Users\SPIC\AppData\Local\Temp' ("Go2-L07-"+[guid]::NewGuid().ToString('N'))
$exitStatus=1
try {
    & wsl.exe -d $distro --cd / --exec /bin/bash $wrapper create $Session
    if($LASTEXITCODE -ne 0){throw 'Cannot create evidence directory'}
    $sessionCreated=$true
    Write-Output "Session $Session"
    Write-Output "Stop from another PowerShell with PROTOTYPE_STOP.ps1 -Session $Session"
    [IO.Directory]::CreateDirectory($logRoot)|Out-Null
    $runtimePath=Join-Path $PSScriptRoot 'L06_RUNTIME.ps1'
    $frozenRuntime=Join-Path $unc 'l06\run_windows.ps1'
    if((Get-FileHash -LiteralPath $runtimePath).Hash -ne (Get-FileHash -LiteralPath $frozenRuntime).Hash){
        throw 'Local bridge differs from the frozen L06 runtime'
    }
    $job=Start-Job -ArgumentList $runtimePath,$bridge,$logRoot -ScriptBlock {
        param($RuntimePath,$BridgePath,$LogPath)
        Set-Location -LiteralPath $LogPath
        & $RuntimePath -Bridge $BridgePath
    }
    $limit=[DateTime]::UtcNow.AddSeconds(95)
    while(-not (Test-Path -LiteralPath (Join-Path $bridge 'ready'))){
        if($job.State -in @('Failed','Stopped','Completed') -or [DateTime]::UtcNow -ge $limit){
            Receive-Job -Job $job
            throw 'Windows inference service failed to become ready'
        }
        if(Test-Path -LiteralPath (Join-Path $folder 'stop.request')){throw 'Stopped before simulator launch'}
        Start-Sleep -Milliseconds 200
    }
    $trials=switch($Mode){
      'motion' { @('motion:trial-1') }
      'safety' { @('safety:safety-1') }
      'verify' { @('motion:trial-1','motion:trial-2','motion:trial-3','safety:safety-1') }
    }
    foreach($entry in $trials){
        if(Test-Path -LiteralPath (Join-Path $folder 'stop.request')){break}
        $kind,$label=$entry.Split(':')
        & wsl.exe -d $distro --cd / --exec /bin/bash $wrapper run $Session $kind $label
        Write-Output ("$label supervisor_exit="+$LASTEXITCODE)
    }
    & wsl.exe -d $distro --cd / --exec /usr/bin/python3 "$root/l07/session_result.py" $Session $Mode
    $exitStatus=$LASTEXITCODE
}
finally {
    if($sessionCreated){
        & wsl.exe -d $distro --cd / --exec /bin/bash $wrapper stop $Session
        & wsl.exe -d $distro --cd / --exec /bin/bash $wrapper done $Session
    }
    if($null -ne $job){
        if(-not (Wait-Job -Job $job -Timeout 95)){
            Stop-Job -Job $job
        }
        $runtimeExited=$job.State -eq 'Completed'
        Receive-Job -Job $job -ErrorAction Continue
        Remove-Job -Job $job
    }
    foreach($name in @('L06-local.stdout','L06-local.stderr')){
        $file=Join-Path $logRoot $name
        if($sessionCreated -and (Test-Path -LiteralPath $file)){
            $saved=Join-Path $folder $name
            Copy-Item -LiteralPath $file -Destination $saved
            if((Get-FileHash -LiteralPath $file).Hash -eq (Get-FileHash -LiteralPath $saved).Hash){
                Remove-Item -LiteralPath $file
            }
        }
    }
    if((Test-Path -LiteralPath $logRoot) -and -not (Get-ChildItem -LiteralPath $logRoot -Force)){
        Remove-Item -LiteralPath $logRoot
    }
    if($sessionCreated){
        [IO.File]::WriteAllText((Join-Path $folder 'windows_runtime_exit.txt'),"$runtimeExited")
        Write-Output "Evidence $folder"
    }
}
if(-not $runtimeExited){exit 1}
exit $exitStatus
