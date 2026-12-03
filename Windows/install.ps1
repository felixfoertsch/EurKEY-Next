# Install or remove the EurKEY layouts for all users of this PC.
#
# Usage, in PowerShell as administrator:
#   powershell -ExecutionPolicy Bypass -File install.ps1
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall
param([switch]$Uninstall)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 3

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
	throw 'Run install.ps1 in PowerShell as administrator.'
}
if (-not [Environment]::Is64BitOperatingSystem) { throw 'EurKEY Next needs 64-bit Windows.' }
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64') {
	throw "EurKEY Next has no layouts for $env:PROCESSOR_ARCHITECTURE Windows yet."
}

# A 32-bit PowerShell sees SysWOW64 under the name System32
$system = if ([Environment]::Is64BitProcess) { "$env:SystemRoot\System32" } else { "$env:SystemRoot\Sysnative" }
$targets = @{ amd64 = $system; wow64 = "$env:SystemRoot\SysWOW64" }
$registry = 'HKLM:\SYSTEM\CurrentControlSet\Control\Keyboard Layouts'
$layouts = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'layouts.json') | ConvertFrom-Json

Add-Type -Namespace EurKEY -Name Native -MemberDefinition '[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern bool MoveFileEx(string from, string to, int flags);'

# Windows keeps a layout in use open, so it cannot be replaced or deleted. It
# can still be renamed; the renamed copy goes at the next restart.
function Remove-InUse([string]$Path) {
	if (-not (Test-Path -LiteralPath $Path)) { return }
	try {
		Remove-Item -LiteralPath $Path -Force
	} catch [System.IO.IOException], [System.UnauthorizedAccessException] {
		$old = "$Path.$([guid]::NewGuid().ToString('N')).old"
		Move-Item -LiteralPath $Path -Destination $old
		# PowerShell passes $null to a string parameter as "", which MoveFileEx rejects
		if (-not [EurKEY.Native]::MoveFileEx($old, [NullString]::Value, 4)) { throw "Cannot schedule $old for removal." }
		Write-Output "$Path is in use; the old copy goes at the next restart."
	}
}

function Get-Owner($Layout) {
	$key = Join-Path $registry $Layout.klid
	if (-not (Test-Path $key)) { return $null }
	return (Get-ItemProperty $key).'Layout File'
}

foreach ($layout in $layouts) {
	$owner = Get-Owner $layout
	if ($owner -and $owner -ne $layout.file) {
		throw "Keyboard layout $($layout.klid) belongs to $owner, not EurKEY Next. Nothing was changed."
	}
	if (-not $Uninstall) {
		$taken = Get-ChildItem $registry | Where-Object {
			$_.PSChildName -ne $layout.klid -and $_.GetValue('Layout Id') -eq $layout.layoutId
		}
		if ($taken) { throw "Layout ID $($layout.layoutId) is taken by $($taken[0].PSChildName). Nothing was changed." }
	}
}

if ($Uninstall) {
	$languages = Get-WinUserLanguageList
	$changed = $false
	foreach ($language in $languages) {
		foreach ($layout in $layouts) {
			$tip = $language.InputMethodTips | Where-Object { $_ -like "*:$($layout.klid)" }
			if ($tip) { $language.InputMethodTips.Remove($tip) | Out-Null; $changed = $true }
		}
	}
	if ($changed) { Set-WinUserLanguageList -LanguageList $languages -Force }
	foreach ($layout in $layouts) {
		if (Get-Owner $layout) { Remove-Item -Path (Join-Path $registry $layout.klid) -Recurse -Force }
		foreach ($target in $targets.Values) { Remove-InUse (Join-Path $target $layout.file) }
		Write-Output "Removed $($layout.name)."
	}
	Write-Output 'Other user accounts keep the layouts in their list until they remove them.'
	exit 0
}

foreach ($layout in $layouts) {
	foreach ($arch in $targets.Keys) {
		$source = Join-Path (Join-Path $PSScriptRoot $arch) $layout.file
		$target = Join-Path $targets[$arch] $layout.file
		if ((Test-Path -LiteralPath $target) -and (Get-FileHash $target).Hash -eq (Get-FileHash $source).Hash) { continue }
		Remove-InUse $target
		Copy-Item -LiteralPath $source -Destination $target
	}
	$key = Join-Path $registry $layout.klid
	New-Item -Path $key -Force | Out-Null
	Set-ItemProperty -Path $key -Name 'Layout File' -Value $layout.file
	Set-ItemProperty -Path $key -Name 'Layout Text' -Value $layout.name
	Set-ItemProperty -Path $key -Name 'Layout Id' -Value $layout.layoutId
	Write-Output "Installed $($layout.name) ($($layout.klid))."
}
Write-Output 'Add a layout under Settings > Time & language > Language & region > English (United States) > Language options > Add a keyboard.'
