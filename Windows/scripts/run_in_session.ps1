# Run a script in the desktop session of the signed-in user and print its output.
#
# Windows loads keyboard layouts only in a desktop session, not in the session
# that SSH gives. A scheduled task reaches the user's session.
#
# Usage: powershell -ExecutionPolicy Bypass -File run_in_session.ps1 <script> "<arguments>" [-Wow64]
param([string]$Script, [string]$Arguments, [switch]$Wow64)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$dir = Split-Path $Script
$out = Join-Path $dir 'session-output.txt'
$code = Join-Path $dir 'session-exit-code.txt'
Remove-Item $out, $code -ErrorAction SilentlyContinue
$wrapper = Join-Path $dir 'session-wrapper.ps1'
$template = 'try { & "@SCRIPT@" @ARGS@ *> "@OUT@"; $c = [int]$LASTEXITCODE } catch { $_ | Out-File -Append "@OUT@"; $c = 1 }; Set-Content "@CODE@" $c'
Set-Content -Encoding UTF8 $wrapper $template.Replace('@SCRIPT@', $Script).Replace('@ARGS@', $Arguments).Replace('@OUT@', $out).Replace('@CODE@', $code)
$user = (Get-CimInstance Win32_ComputerSystem).UserName
$action = New-ScheduledTaskAction -Execute $(if ($Wow64) { "$env:SystemRoot\SysWOW64\WindowsPowerShell\v1.0\powershell.exe" } else { 'powershell.exe' }) -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $wrapper + '"')
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive
$name = 'EurKEY Next test'
Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Force | Out-Null
try {
	Start-ScheduledTask -TaskName $name
	$deadline = (Get-Date).AddMinutes(5)
	while (-not (Test-Path $code) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }
	Start-Sleep -Milliseconds 500
} finally {
	Unregister-ScheduledTask -TaskName $name -Confirm:$false
}
if (-not (Test-Path $code)) { throw "$Script did not finish within 5 minutes" }
Get-Content $out
exit [int](Get-Content $code)
