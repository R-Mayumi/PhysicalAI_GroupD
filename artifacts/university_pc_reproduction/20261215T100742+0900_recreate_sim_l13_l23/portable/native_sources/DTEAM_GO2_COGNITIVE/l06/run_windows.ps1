param([string]$Bridge='\\wsl.localhost\Ubuntu-22.04\home\spic\DTEAM_GO2_COGNITIVE\evidence\L06\raw\bridge')
$ErrorActionPreference='Stop'
$exe='C:/Users/SPIC/.lmstudio/extensions/backends/llama.cpp-win-x86_64-vulkan-avx2-2.86.0/llama-server.exe'
$m='C:/Users/SPIC/.lmstudio/models/lmstudio-community/Qwen3.5-4B-GGUF/Qwen3.5-4B-Q4_K_M.gguf'
$uri='http://127.0.0.1:19677'

if(Get-Process llama-server,llmster,ollama -ErrorAction SilentlyContinue){throw 'Another local runtime already active'}
$l=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,19677);$l.Start();$l.Stop()
$a=@('--model',$m,'--host','127.0.0.1','--port','19677','--alias','l06-qwen','--ctx-size','4096','--threads','5','--n-gpu-layers','99','--parallel','1','--no-webui','--no-ui-mcp-proxy','--no-warmup','--reasoning-budget','0','--reasoning-format','deepseek')
$cwd=(Get-Location).Path
$j=Start-Process -FilePath $exe -ArgumentList $a -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $cwd 'L06-local.stderr') -RedirectStandardOutput (Join-Path $cwd 'L06-local.stdout')
try{
 $ready=$false
 for($i=0;$i -lt 55;$i++){if($j.HasExited){throw "runtime exited $($j.ExitCode)"};try{if((Invoke-RestMethod -NoProxy -TimeoutSec 2 -Uri "$uri/health").status -eq 'ok'){$ready=$true;break}}catch{};Start-Sleep -Milliseconds 650}
 if(-not $ready){throw 'Local runtime not ready'}
 $props=Invoke-RestMethod -NoProxy -TimeoutSec 5 -Uri "$uri/props"
 [IO.File]::WriteAllText((Join-Path $Bridge 'props.json'),($props|ConvertTo-Json -Depth 25))
 [IO.File]::WriteAllText((Join-Path $Bridge 'ready'),([DateTimeOffset]::UtcNow.ToString('o')))
 $until=[DateTime]::UtcNow.AddSeconds(1100)
 while([DateTime]::UtcNow -lt $until -and -not (Test-Path -LiteralPath (Join-Path $Bridge 'done'))){
  foreach($p in (Get-ChildItem -LiteralPath $Bridge -File -Filter '*.request'|Sort-Object Name)){
   $out=Join-Path $Bridge ($p.BaseName+'.answer')
   if(Test-Path -LiteralPath $out){continue}
   $q=Get-Content -LiteralPath $p.FullName -Raw -Encoding utf8|ConvertFrom-Json -AsHashtable
   $body=@{model='l06-qwen';temperature=0;seed=42;max_tokens=140;cache_prompt=$false;chat_template_kwargs=@{enable_thinking=$false};response_format=@{type='json_schema';json_schema=@{name='L06SkillDecision';strict=$true;schema=$q.schema}};messages=@(@{role='system';content=$q.system},@{role='user';content=($q.input|ConvertTo-Json -Depth 28 -Compress)})}
   $sw=[Diagnostics.Stopwatch]::StartNew();$t=[DateTimeOffset]::UtcNow.ToString('o')
   [IO.File]::WriteAllText((Join-Path $Bridge ($p.BaseName+'.started')),$t)
   $r=@{request=$body;started_utc=$t;model='Qwen3.5-4B';quant='Q4_K_M';context=4096}
   try{
    $a=Invoke-RestMethod -NoProxy -Uri "$uri/v1/chat/completions" -TimeoutSec 80 -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes(($body|ConvertTo-Json -Depth 42 -Compress)))
    $r.response=$a;$r.actual=$a.choices[0].message.content;$r.finish=$a.choices[0].finish_reason
   }catch{$r.error=$_.Exception.Message}
   $r.elapsed_s=$sw.Elapsed.TotalSeconds;$r.finished_utc=[DateTimeOffset]::UtcNow.ToString('o')
   [IO.File]::WriteAllText($out+'.tmp',($r|ConvertTo-Json -Depth 45 -Compress));[IO.File]::Move($out+'.tmp',$out)
   "$($p.BaseName) $($r.elapsed_s) $($r.finish) $($r.error)"
  }
  Start-Sleep -Milliseconds 125
 }
}finally{if(-not $j.HasExited){Stop-Process -Id $j.Id};$j.WaitForExit()}

