#requires -Version 5.1
[CmdletBinding()]
param(
  [Parameter(Position=0)]
  [ValidateSet('Check','Setup','Start','Full','Lean','Rebuild','Verify','Demo','Test','FlowTest','Status','Logs','Stop','Backup','Restore','Activate','Inspect','List','RemoveLimits')]
  [string]$Action = 'Check',
  [Parameter(Position=1)][ValidatePattern('^[a-zA-Z0-9-]{1,60}$')][string]$Id
)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitProcess) {
  throw 'Use 64-bit Windows PowerShell on the Windows laptop.'
}
$Distro = 'AvaCore01'
$Base = 'D:\Ava'
$Disk = "$Base\WSL\$Distro"
$State = "$Base\Host-01"
$Wsl = "$env:WINDIR\System32\wsl.exe"
$Config = Join-Path $env:USERPROFILE '.wslconfig'
$ConfigReceipt = "$State\limits.sha256"
$Root = $PSScriptRoot
$WslHome = "\\wsl.localhost\$Distro\var\lib\ava-core-01"
$IsElevated = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$PSNativeCommandUseErrorActionPreference = $false

function Get-AvaDistros {
  $lx = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss'
  if (Test-Path -LiteralPath $lx) {
    Get-ChildItem -LiteralPath $lx | ForEach-Object {
      $row = Get-ItemProperty -LiteralPath $_.PSPath
      if ($row.DistributionName) { $row }
    }
  }
}

function Get-AvaInventory {
  $os = Get-CimInstance -ClassName Win32_OperatingSystem
  $cv = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
  $cs = Get-CimInstance -ClassName Win32_ComputerSystem
  $cpu = Get-CimInstance -ClassName Win32_Processor | Select-Object -First 1
  $ram = @(Get-CimInstance -ClassName Win32_PhysicalMemory)
  $c = Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DeviceID='C:'"
  $d = Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DeviceID='D:'"
  $installs = foreach ($name in 'git.exe','python.exe','py.exe','node.exe','docker.exe','wsl.exe','psql.exe') {
    $bin = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($bin) {
      if ($bin.Source -like '*\Microsoft\WindowsApps\*') { "$name = Windows app alias, unverified" }
      else { "$name = found $($bin.FileVersionInfo.ProductVersion)" }
    } else { "$name = absent from PATH" }
  }
  $feature = 'Not queried without admin'
  if ($IsElevated) {
    try { $feature = [string](Get-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform).State }
    catch { $feature = 'Unknown' }
  }
  $pending = (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') -or
             (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')
  $virtual = [bool]($cpu.VirtualizationFirmwareEnabled -or $cs.HypervisorPresent)
  $wslService = [bool](Get-Service -Name WslService -ErrorAction SilentlyContinue)
  $release = 'Check servicing status at learn.microsoft.com/windows/release-health'
  if ([int]$os.BuildNumber -ge 26200) { $release = 'Windows 11 25H2 or newer build. Check Windows Update for patches.' }
  elseif ([int]$os.BuildNumber -eq 26100 -and $cv.EditionID -match 'Enterprise|Education') { $release = '24H2 Enterprise/Education. Check Windows Update.' }
  else { $release = 'Review Windows servicing or ESU status before use. Some older desktop editions are out of support.' }
  $ports = @(Get-NetTCPConnection -State Listen -LocalPort 8000,5678 -ErrorAction SilentlyContinue |
    ForEach-Object { "$($_.LocalAddress) port $($_.LocalPort)" })
  [pscustomobject][ordered]@{
    Windows=$os.Caption; Edition=$cv.EditionID; Release=$cv.DisplayVersion
    Build="$($os.BuildNumber).$($cv.UBR)"; Servicing=$release
    Model=$cs.Model; CPU=$cpu.Name; Architecture=$env:PROCESSOR_ARCHITECTURE
    LogicalProcessors=$cs.NumberOfLogicalProcessors; VirtualizationOrHypervisor=$virtual
    SLAT=$cpu.SecondLevelAddressTranslationExtensions; HypervisorPresent=$cs.HypervisorPresent
    RAMInstalledGiB=[math]::Round(($ram | Measure-Object -Property Capacity -Sum).Sum/1GB,1)
    RAMAvailableMiB=[math]::Round($os.FreePhysicalMemory/1024); OccupiedSlots=$ram.Count
    CFreeGiB=[math]::Round($c.FreeSpace/1GB,1); DFreeGiB=[math]::Round($d.FreeSpace/1GB,1)
    DFixedNTFS=[bool]($d.DriveType -eq 3 -and $d.FileSystem -eq 'NTFS')
    Elevated=$IsElevated; RebootPending=$pending; VirtualMachinePlatform=$feature
    WSLPackageService=$wslService; ExistingLimitsFile=(Test-Path -LiteralPath $Config)
    WSLDistributions=(@(Get-AvaDistros | ForEach-Object { "$($_.DistributionName) (WSL$($_.Version))" }) -join ', ')
    WindowsTools=($installs -join ', '); ListeningPorts=($ports -join ', ')
    WSLCommandCompatible=[bool]($os.ProductType -eq 1 -and [int]$os.BuildNumber -ge 19041 -and
        $env:PROCESSOR_ARCHITECTURE -eq 'AMD64' -and $virtual)
    LastBootUTC=$os.LastBootUpTime.ToUniversalTime().ToString('o')
  }
}

function Invoke-AvaLinux {
  param([string[]]$Arguments)
  & $Wsl --distribution $Distro --user root --exec @Arguments
  if ($LASTEXITCODE -ne 0) { throw "WSL command failed ($LASTEXITCODE). See the lines above and README.md." }
}
function Invoke-AvaStack {
  param([string]$Operation, [string]$Value)
  $parts = @('/bin/bash',"$LinuxRoot/ops/stack.sh",$Operation)
  if ($Value) { $parts += $Value }
  Invoke-AvaLinux -Arguments $parts
}
function Test-AvaRunning {
  $names = (& $Wsl --list --running --quiet | Out-String) -replace '\x00',''
  if ($LASTEXITCODE -ne 0) { throw 'Could not list WSL distributions.' }
  return @($names -split '\r?\n' | ForEach-Object { $_.Trim() }) -contains $Distro
}
function Assert-AvaDistro {
  $reg = @(Get-AvaDistros | Where-Object { $_.DistributionName -eq $Distro })
  if ($reg.Count -ne 1) { throw 'AvaCore01 is missing. Run Setup.' }
  $location = ([string]$reg[0].BasePath -replace '^\\\\\?\\','').TrimEnd('\')
  if ($location -ne $Disk -or $reg[0].Version -ne 2 -or -not (Test-Path "$State\imported")) {
    throw 'Distro identity, location or WSL version mismatch. No existing distro was adopted.'
  }
}
function Set-AvaLimits {
  if (Test-Path -LiteralPath $Config) {
    Write-Host 'Preserving existing .wslconfig. Review your WSL limits if RAM is tight.'
    return
  }
  if (@(Get-AvaDistros | Where-Object { $_.DistributionName -ne $Distro }).Count -gt 0) {
    Write-Warning 'Other WSL distros found. Skipping global limits. Container caps still apply.'
    return
  }
  $content = "[wsl2]`r`nmemory=3GB`r`nprocessors=2`r`nswap=1GB`r`nlocalhostForwarding=true`r`n"
  $stream = [IO.File]::Open($Config,[IO.FileMode]::CreateNew)
  try {
    $bytes = [Text.Encoding]::ASCII.GetBytes($content)
    $stream.Write($bytes,0,$bytes.Length)
  } finally { $stream.Dispose() }
  (Get-FileHash -LiteralPath $Config -Algorithm SHA256).Hash | Set-Content -LiteralPath $ConfigReceipt -Encoding ASCII
  Write-Host 'Created global WSL limits for this Windows user. Use RemoveLimits to undo.'
}
function Install-AvaEnvironment {
  $info = Get-AvaInventory
  $info | Format-List | Out-Host
  if (-not $info.WSLCommandCompatible) { throw 'Check Windows build, x64 CPU and firmware virtualization. No changes made.' }
  if ($info.SLAT -eq $false -and -not $info.HypervisorPresent) { throw 'SLAT was not detected. Verify WSL2 compatibility before Setup.' }
  if (-not $info.DFixedNTFS) { throw 'A fixed NTFS D: volume is needed for this target. No disk changes made.' }
  if ($info.DFreeGiB -lt 12 -or $info.CFreeGiB -lt 3) { throw 'Low disk space. Allow 12 GiB on D: and 3 GiB on C: for this setup.' }
  if ($info.RAMAvailableMiB -lt 2500) { Write-Warning 'Close the game or spare browser tabs before building.' }
  if (-not (Test-Path $Wsl)) { throw 'wsl.exe missing. Review the Windows Update and WSL instructions in README.md.' }
  if ($info.RebootPending) { Write-Warning 'Windows already reports a pending restart. No reboot was issued. Reconnect and run Setup after your planned restart.'; return }
  if (-not $info.WSLPackageService -or $info.VirtualMachinePlatform -in @('Disabled','DisabledWithPayloadRemoved','EnablePending')) {
    if (-not $IsElevated) { throw 'Open Windows PowerShell as Administrator under this same Windows account and run Setup for WSL.' }
    if ($info.VirtualMachinePlatform -eq 'EnablePending') { Write-Warning 'WSL needs your manual restart. No reboot issued.'; return }
    Write-Host 'Enabling WSL without a default Linux distro. No automatic restart.'
    if (-not $info.WSLPackageService) {
      & $Wsl --install --no-distribution
      $result = $LASTEXITCODE
      if ($result -notin @(0,3010)) { throw "WSL installation returned $result. See recovery in README.md." }
    } else {
      Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform -All -NoRestart | Out-Null
    }
    Write-Warning 'PAUSED. Save work and plan a manual Windows restart with remote access available. Reconnect and run Setup again. Ava will not restart Windows.'
    return
  }
  & $Wsl --version
  if ($LASTEXITCODE -ne 0) { throw 'A current WSL package is required. See README.md for the official update command.' }
  New-Item -ItemType Directory -Path $State -Force | Out-Null
  $existing = @(Get-AvaDistros | Where-Object { $_.DistributionName -eq $Distro })
  if ($existing.Count -eq 0) {
    if ((Test-Path $Disk) -or (Test-Path "$State\imported")) { throw 'Previous distro files found. Preserve them and follow recovery before reimporting.' }
    $filename = 'ubuntu-base-24.04.5-base-amd64.tar.gz'
    $uri = "https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/$filename"
    $expected = 'e77b6f10c2590cef872b33ee9f635a0e3fd1f57fb074c0e52b5c7f56147a0c86'
    $archive = "$State\$filename"
    if (-not (Test-Path -LiteralPath $archive)) {
      Write-Host 'Downloading the pinned Ubuntu Base archive from Canonical.'
      Invoke-WebRequest -Uri $uri -OutFile "$archive.part" -UseBasicParsing
      if ((Get-FileHash "$archive.part" -Algorithm SHA256).Hash -ne $expected) { throw 'Ubuntu checksum mismatch. Import cancelled.' }
      Move-Item -LiteralPath "$archive.part" -Destination $archive
    }
    if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $expected) { throw 'Cached Ubuntu image failed verification. Import cancelled.' }
    Set-AvaLimits
    New-Item -ItemType Directory -Path $Disk -Force | Out-Null
    & $Wsl --import $Distro $Disk $archive --version 2
    if ($LASTEXITCODE -ne 0) { throw 'WSL import failed. No distro will be removed. See README.md.' }
    Set-Content -LiteralPath "$State\imported" -Value $Disk -Encoding ASCII
  }
  Assert-AvaDistro
  Invoke-AvaLinux -Arguments @('/usr/bin/touch','/etc/ava-core-01')
  & $Wsl -d $Distro -u root --exec /usr/bin/test -f /etc/ava-installed-versions
  if ($LASTEXITCODE -ne 0) { Invoke-AvaLinux -Arguments @('/bin/bash',"$LinuxRoot/ops/bootstrap.sh") }
  Invoke-AvaLinux -Arguments @('/bin/cat','/etc/ava-installed-versions')
  $script:SetupReady = $true
}

function Start-AvaEngine {
  & $Wsl -d $Distro -u root --exec /bin/sh -c '/usr/bin/docker -H unix:///var/run/docker.sock info >/dev/null 2>&1'
  if ($LASTEXITCODE -eq 0) { return }
  $arguments = @('-d',$Distro,'-u','root','--exec','/bin/bash',"$LinuxRoot/ops/engine.sh",'up')
  $engineProcess = Start-Process -FilePath $Wsl -ArgumentList $arguments -WindowStyle Hidden -PassThru
  for ($i=0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    if ($engineProcess.HasExited -and $engineProcess.ExitCode -ne 0) { break }
    & $Wsl -d $Distro -u root --exec /bin/sh -c '/usr/bin/docker -H unix:///var/run/docker.sock info >/dev/null 2>&1'
    if ($LASTEXITCODE -eq 0) { return }
  }
  & $Wsl -d $Distro -u root --exec /usr/bin/tail -n 15 /var/log/ava-engine.log
  throw 'Docker did not start. No Windows settings were disabled. See the engine log and README.md.'
}

function Test-AvaLoopback {
  param([string]$Url)
  $q = [Net.HttpWebRequest]::Create($Url)
  $q.Proxy = $null
  $q.Timeout = 6000
  $q.AllowAutoRedirect = $false
  $res = $q.GetResponse()
  try {
    if ([int]$res.StatusCode -ne 200) { throw "HTTP check failed for $Url" }
    $reader = New-Object IO.StreamReader($res.GetResponseStream())
    try { $value = $reader.ReadToEnd() | ConvertFrom-Json } finally { $reader.Dispose() }
    if ($Url -like '*/readyz' -and $value.service -ne 'ava-core') { throw 'Port 8000 belongs to another process.' }
    if ($value.status -notin @('ready','ok')) { throw 'Unexpected readiness response.' }
    Write-Host "Windows loopback passed  $Url"
  } finally { $res.Dispose() }
}

function Export-AvaSnapshot {
  $name = (Get-Content -LiteralPath "$WslHome\latest" -Raw).Trim()
  if ($name -notmatch '^[0-9]{14}[a-f0-9]{6}$') { throw 'Invalid backup name.' }
  $inputFile = "$WslHome\backups\$name.tgz"
  if ((Get-Item -LiteralPath $inputFile).Length -gt 128MB) {
    Write-Warning 'Private backup retained in WSL. Windows export skipped above 128 MiB to limit RAM usage.'
    return
  }
  Add-Type -AssemblyName System.Security
  $target = "$Base\Backups"
  New-Item -ItemType Directory -Path $target -Force | Out-Null
  if (Test-Path "$target\$name.dpapi") { throw 'A matching backup already exists.' }
  $blob = [IO.File]::ReadAllBytes($inputFile)
  try {
    $wrapped = [Security.Cryptography.ProtectedData]::Protect($blob,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    [IO.File]::WriteAllBytes("$target\$name.dpapi",$wrapped)
  } finally { [Array]::Clear($blob,0,$blob.Length) }
  Write-Host "Encrypted Windows copy for this Windows account  $target\$name.dpapi"
}
function Import-AvaSnapshot {
  if ($Id -notmatch '^[0-9]{14}[a-f0-9]{6}$') { throw 'Restore requires the printed backup ID.' }
  $target = "$WslHome\backups\$Id.tgz"
  if (-not (Test-Path -LiteralPath $target)) {
    Add-Type -AssemblyName System.Security
    $wrapped = [IO.File]::ReadAllBytes("$Base\Backups\$Id.dpapi")
    $blob = [Security.Cryptography.ProtectedData]::Unprotect($wrapped,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    try {
      $stream = [IO.File]::Open($target,[IO.FileMode]::CreateNew)
      try { $stream.Write($blob,0,$blob.Length) } finally { $stream.Dispose() }
    } finally { [Array]::Clear($blob,0,$blob.Length) }
    Invoke-AvaLinux -Arguments @('/bin/chmod','600',"/var/lib/ava-core-01/backups/$Id.tgz")
  }
}

if ($Action -eq 'Check') {
  Get-AvaInventory | Format-List
  Write-Host 'Check only. No installation, configuration or reboot requested.'
  return
}
if ($Action -eq 'RemoveLimits') {
  if (-not ((Test-Path $ConfigReceipt) -and (Test-Path $Config))) { throw 'No Ava-created limits file found.' }
  if ((Get-FileHash -LiteralPath $Config -Algorithm SHA256).Hash -ne (Get-Content $ConfigReceipt -Raw).Trim()) {
    throw 'The WSL settings have been edited. They were preserved.'
  }
  Move-Item -LiteralPath $Config -Destination "$State\limits-$(Get-Date -Format yyyyMMddHHmmss).saved"
  Write-Host 'Limits archived. WSL defaults return on the next cold start.'
  return
}
if ($Root -notmatch '^D:\\Ava\\[a-zA-Z0-9_.-]+$') { throw 'Extract the Core-0.1 directory under D:\Ava first. See README.md.' }
$LinuxRoot = '/mnt/d/' + ($Root.Substring(3) -replace '\\','/')
if ($Action -in @('Inspect','Restore','Activate') -and -not $Id) { throw "$Action requires an ID. See README.md." }
if ($Action -eq 'Setup') {
  $script:SetupReady = $false
  Install-AvaEnvironment
  if (-not $script:SetupReady) { return }
}
Assert-AvaDistro
if ($Action -in @('Stop','Status') -and -not (Test-AvaRunning)) {
  Write-Host 'AvaCore01 is stopped.'
  return
}
if ($Action -eq 'Stop') {
  & $Wsl -d $Distro -u root --exec /usr/bin/test -S /var/run/docker.sock
  if ($LASTEXITCODE -eq 0) { Invoke-AvaStack -Operation 'stop' }
  Invoke-AvaLinux -Arguments @('/bin/bash',"$LinuxRoot/ops/engine.sh",'down')
  & $Wsl --terminate $Distro
  if ($LASTEXITCODE -ne 0) { throw 'Could not terminate AvaCore01. Check wsl --list --verbose.' }
  Write-Host 'Ava stopped. Persistent volumes preserved. Other WSL distros were left alone.'
  return
}
if ($Action -eq 'Status') {
  & $Wsl -d $Distro -u root --exec /usr/bin/test -S /var/run/docker.sock
  if ($LASTEXITCODE -ne 0) { Write-Host 'Ava distro running. Docker engine offline.'; return }
}
Start-AvaEngine
if ($Action -eq 'Setup') {
  Invoke-AvaStack -Operation 'init'
  Invoke-AvaStack -Operation 'start'
} else {
  if ($Action -eq 'Restore') { Import-AvaSnapshot }
  Invoke-AvaStack -Operation ($Action.ToLowerInvariant()) -Value $Id
  if ($Action -eq 'Backup') { Export-AvaSnapshot }
}
if ($Action -in @('Setup','Start','Full','Lean','Rebuild','Verify','Demo')) {
  Test-AvaLoopback 'http://127.0.0.1:8000/readyz'
}
if ($Action -eq 'Full') { Test-AvaLoopback 'http://127.0.0.1:5678/healthz/readiness' }
