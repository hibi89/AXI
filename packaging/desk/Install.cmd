@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "AXISOURCE=%~dp0"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $src=$env:AXISOURCE; $base=Join-Path $env:LOCALAPPDATA 'IL-LABS\AXI'; $dst=Join-Path $base ('App-0.9-'+[guid]::NewGuid().ToString('N').Substring(0,8)); $entries=Get-Content -LiteralPath (Join-Path $src 'SHA256SUMS.txt'); $files=@('AXI.pyz','AXI.cmd','START.txt','Install.cmd'); $start='AXI.cmd'; if(Test-Path -LiteralPath (Join-Path $src 'AXI.exe')){$files+='AXI.exe'; $files+='NOTICES.txt'; $start='AXI.exe'}; foreach($name in $files){$b=[IO.File]::ReadAllBytes((Join-Path $src $name)); $sha=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($b)).Replace('-',''); if($entries -notcontains ($sha+'  '+$name)){throw ('File check failed '+$name)}}; [IO.Directory]::CreateDirectory($dst) | Out-Null; foreach($name in $files+@('SHA256SUMS.txt')){[IO.File]::Copy((Join-Path $src $name),(Join-Path $dst $name),$false)}; $link=Join-Path ([Environment]::GetFolderPath('Programs')) 'AXI - IL LABS.lnk'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($link); $s.TargetPath=Join-Path $dst $start; $s.WorkingDirectory=$dst; $s.Save(); [Console]::WriteLine($dst); Write-Host 'Installed. Open AXI - IL LABS in the Start menu.'"
if errorlevel 1 (
  echo AXI installation did not finish. Check extracted files.
  pause
  exit /b 1
)
pause
