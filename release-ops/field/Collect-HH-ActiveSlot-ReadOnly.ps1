# SOKNA HH / Maintenance 0.3.30: read-only evidence collection.
# No services, release files, links, databases or Maintenance state are modified.
# Windows PowerShell 5.1 compatible. Run on the affected Windows machine.
[CmdletBinding()]
param(
    [string]$InstallRoot = '',
    [string]$OutputFile = ''
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$TrustedSha256 = 'fd36bf0170a357aa3d0a283e9989fa0b442607f238bb70b659c2def8f5791598'
$TrustedLength = 7303

function Read-FileEvidence([string]$Path) {
    $r = [ordered]@{
        path = $Path; present = $false; size_bytes = $null;
        sha256 = $null; reparse_point = $false; error_code = ''
    }
    try {
        if ([IO.Directory]::Exists($Path)) {
            $r.error_code = 'IS_DIRECTORY'
            return $r
        }
        if (-not [IO.File]::Exists($Path)) {
            $r.error_code = 'MISSING'
            return $r
        }
        $f = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
        $r.present = $true
        $r.size_bytes = [long]$f.Length
        $r.reparse_point = [bool](($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)
        if ($r.reparse_point) {
            $r.error_code = 'FILE_REDIRECTED'
            return $r
        }
        $r.sha256 = (Get-FileHash -LiteralPath $Path -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
    }
    catch {
        $r.error_code = 'READ_ERROR'
    }
    return $r
}

function Normalize-JunctionTarget([string]$WebRoot, [string]$RawTarget) {
    if ([string]::IsNullOrWhiteSpace($RawTarget)) { return $null }
    $t = $RawTarget.Trim()
    if ($t.StartsWith('\\?\') -or $t.StartsWith('\??\')) {
        $t = $t.Substring(4)
    }
    if (-not [IO.Path]::IsPathRooted($t)) {
        $t = Join-Path -Path (Split-Path -Path $WebRoot -Parent) -ChildPath $t
    }
    return [IO.Path]::GetFullPath($t).TrimEnd([char]'\')
}

if ([string]::IsNullOrWhiteSpace($InstallRoot)) {
    $possible = @('D:\SOKNA', 'E:\SOKNA', 'C:\SOKNA') | Where-Object {
        (Test-Path -LiteralPath (Join-Path $_ 'Web') -PathType Container) -and
        (Test-Path -LiteralPath (Join-Path $_ 'LocalWeb') -PathType Container)
    }
    if (@($possible).Count -ne 1) {
        throw 'Installation root could not be resolved uniquely. Supply -InstallRoot with the actual SOKNA path.'
    }
    $InstallRoot = [string]@($possible)[0]
}
$InstallRoot = [IO.Path]::GetFullPath($InstallRoot).TrimEnd([char]'\')
$webRoot = Join-Path $InstallRoot 'Web'
$persistentFile = Join-Path $InstallRoot 'LocalWeb\persistent\public\local-recovery.php'
$releasesRoot = [IO.Path]::GetFullPath((Join-Path $InstallRoot 'LocalWeb\releases')).TrimEnd([char]'\')
$webFile = Join-Path $webRoot 'public\local-recovery.php'

$junction = [ordered]@{
    path = $webRoot; is_reparse_point = $false;
    link_type = ''; target = $null;
    target_within_managed_releases = $false; error_code = ''
}
$slotFile = $null
try {
    $item = Get-Item -LiteralPath $webRoot -Force -ErrorAction Stop
    $junction.is_reparse_point = [bool](($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)
    if ($junction.is_reparse_point) {
        $property = $item.PSObject.Properties['LinkType']
        if ($null -ne $property -and $null -ne $property.Value) {
            $junction.link_type = [string]$property.Value
        }
        $property = $item.PSObject.Properties['Target']
        if ($null -eq $property -or $null -eq $property.Value) {
            $junction.error_code = 'LINK_TARGET_UNAVAILABLE'
        }
        else {
            $targets = @($property.Value)
            if ($targets.Count -ne 1) {
                $junction.error_code = 'MULTIPLE_OR_UNUSABLE_TARGETS'
            }
            else {
                $junction.target = Normalize-JunctionTarget $webRoot ([string]$targets[0])
                $expectedPrefix = $releasesRoot + '\'
                $junction.target_within_managed_releases =
                    $junction.target.StartsWith($expectedPrefix, [StringComparison]::OrdinalIgnoreCase)
                if ($junction.target_within_managed_releases) {
                    $slotFile = Join-Path $junction.target 'public\local-recovery.php'
                }
                else {
                    $junction.error_code = 'UNEXPECTED_JUNCTION_TARGET_NO_SLOT_FILE_READ'
                }
            }
        }
    }
    else {
        $junction.error_code = 'WEB_IS_NOT_A_JUNCTION'
    }
}
catch {
    $junction.error_code = 'WEB_JUNCTION_READ_ERROR'
}

$active = if ($null -ne $slotFile) {
    Read-FileEvidence $slotFile
} else {
    [ordered]@{
        path = $null; present = $false; size_bytes = $null;
        sha256 = $null; reparse_point = $false; error_code = 'ACTIVE_SLOT_NOT_RESOLVED'
    }
}
$active['same_target_as_web_junction'] = [bool]($null -ne $slotFile -and $junction.is_reparse_point -and $junction.target_within_managed_releases)
$persistent = Read-FileEvidence $persistentFile
$alias = if ($active['same_target_as_web_junction']) {
    Read-FileEvidence $webFile
} else {
    [ordered]@{
        path = $webFile; present = $false; size_bytes = $null;
        sha256 = $null; reparse_point = $false; error_code = 'WEB_ALIAS_NOT_FOLLOWED_UNTIL_TARGET_VERIFIED'
    }
}
$trusted = [bool](
    $active.present -and ($active.size_bytes -eq $TrustedLength) -and
    ($active.sha256 -eq $TrustedSha256) -and (-not $active.reparse_point) -and
    $persistent.present -and ($persistent.size_bytes -eq $TrustedLength) -and
    ($persistent.sha256 -eq $TrustedSha256) -and (-not $persistent.reparse_point) -and
    $alias.present -and ($alias.sha256 -eq $TrustedSha256) -and
    $active.same_target_as_web_junction
)
$report = [ordered]@{
    format = 'sokna-hh-active-slot-readonly-field-evidence-v1'
    captured_at_utc = [DateTime]::UtcNow.ToString('o')
    host_mutation_performed = $false
    component = 'local'
    installed_root = $InstallRoot
    expected_recovery_sha256 = $TrustedSha256
    expected_recovery_size_bytes = $TrustedLength
    web_junction = $junction
    active_slot = $active
    persistent = $persistent
    web_alias = $alias
    both_trusted_at_snapshot = $trusted
    qa_only = $true
    production_authorized = $false
}
if ([string]::IsNullOrWhiteSpace($OutputFile)) {
    $desktop = Join-Path $env:USERPROFILE 'Desktop'
    $outDir = if (Test-Path -LiteralPath $desktop -PathType Container) { $desktop } else { $env:TEMP }
    $OutputFile = Join-Path $outDir 'SOKNA-HH-ACTIVE-SLOT-READONLY.json'
}
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $OutputFile -Encoding UTF8 -ErrorAction Stop
Write-Host ('Evidence saved: ' + $OutputFile)
Write-Host ('Slot path resolved: ' + [bool]$active['same_target_as_web_junction'])
Write-Host ('All three recovery overlays trusted at snapshot: ' + $trusted)
Write-Host 'No SOKNA application or Maintenance file has been modified.'
