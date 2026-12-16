param([string]$Session='ryn02-scan01')
$ErrorActionPreference='Stop'
if($Session -notmatch '^[a-z0-9][a-z0-9-]{0,42}$'){throw 'Invalid session name'}
$linux='/home/spic/DTEAM_GO2_PERCEPTION'
$root='\\wsl.localhost\Ubuntu-22.04\home\spic\DTEAM_GO2_PERCEPTION'
$run=Join-Path $root "evidence\P01\raw\runs\$Session"
$bridge=Join-Path $run 'bridge'
if(-not (Test-Path -LiteralPath $bridge)){
 & wsl.exe -d Ubuntu-22.04 --cd / --exec /bin/bash "$linux/SCAN_01.sh" prepare $Session
 if($LASTEXITCODE -ne 0){throw 'Prepare failed'}
}
$runtime=Join-Path (Get-Location) 'L07_PROTOTYPE\L06_RUNTIME.ps1'
$original='\\wsl.localhost\Ubuntu-22.04\home\spic\DTEAM_GO2_COGNITIVE\l07\L06_RUNTIME.ps1'
if((Get-FileHash -LiteralPath $runtime).Hash -ne (Get-FileHash -LiteralPath $original).Hash){throw 'Frozen bridge mismatch'}
$work=Join-Path 'C:\Users\SPIC\AppData\Local\Temp' ("Go2-P01-"+[guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($work)|Out-Null
$j=Start-Job -ArgumentList $runtime,$bridge,$work -ScriptBlock {
 param($Script,$Mailbox,$LogRoot)
 Set-Location -LiteralPath $LogRoot
 & $Script -Bridge $Mailbox
}
$rc=1
try {
 $deadline=[DateTime]::UtcNow.AddSeconds(85)
 while(-not (Test-Path -LiteralPath (Join-Path $bridge 'ready'))){
  if($j.State -ne 'Running' -or [DateTime]::UtcNow -ge $deadline){Receive-Job $j;throw 'Local model startup failed'}
  if(Test-Path -LiteralPath (Join-Path $run 'stop.request')){throw 'Operator stop'}
  Start-Sleep -Milliseconds 180
 }
 & wsl.exe -d Ubuntu-22.04 --cd / --exec /bin/bash "$linux/SCAN_01.sh" run $Session
 $rc=$LASTEXITCODE
}
finally{
 [IO.File]::WriteAllText((Join-Path $bridge 'done'),'')
 if(-not (Wait-Job -Job $j -Timeout 95)){Stop-Job -Job $j}
 $jobState=[string]$j.State
 Receive-Job -Job $j -ErrorAction Continue
 Remove-Job -Job $j
 foreach($name in 'L06-local.stdout','L06-local.stderr'){
   $from=Join-Path $work $name
   if(Test-Path -LiteralPath $from){
      $to=Join-Path $run $name
      Copy-Item -LiteralPath $from -Destination $to
      if((Get-FileHash -LiteralPath $from).Hash -eq (Get-FileHash -LiteralPath $to).Hash){Remove-Item -LiteralPath $from}
   }
 }
 if(-not (Get-ChildItem -LiteralPath $work -Force)){Remove-Item -LiteralPath $work}
 [IO.File]::WriteAllText((Join-Path $run 'windows.exit'),$jobState)
}
if($jobState -ne 'Completed'){exit 1}
exit $rc
