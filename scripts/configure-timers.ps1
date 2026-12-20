
#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Audits Windows boot clock configuration and optionally removes explicit HPET overrides.
.DESCRIPTION
    By default, runs in read-only audit mode to record the baseline BCD state.
    Pass -Apply to remove any explicit 'useplatformclock' override (allowing Windows to use
    the CPU's native Invariant TSC) and disable dynamic ticks.
    Note: If 'useplatformclock' is already absent, Windows likely defaults to TSC; a null
    change is an expected and valid experimental result.
.EXAMPLE
    .\configure-timers.ps1          # Audit only (safe)
    .\configure-timers.ps1 -Apply   # Apply changes (requires reboot)
#>

param(
    [switch]$Apply
)

Write-Host "=== Current Windows Boot Clock Configuration (Baseline) ===" -ForegroundColor Cyan
$BcdOutput = bcdedit /enum "{current}"
$BcdOutput | Select-String -Pattern "useplatformclock|disabledynamictick|tscsyncpolicy"

$HasPlatformClock = $BcdOutput | Select-String -Pattern "useplatformclock"
$HasDynamicTick   = $BcdOutput | Select-String -Pattern "disabledynamictick"

if (-not $HasPlatformClock) {
    Write-Host "[Audit] 'useplatformclock' is NOT set (Windows uses default timer selection, typically Invariant TSC)." -ForegroundColor Yellow
} else {
    Write-Host "[Audit] 'useplatformclock' override detected: $HasPlatformClock" -ForegroundColor Magenta
}

if (-not $Apply) {
    Write-Host "`nAudit complete. No changes were made. Run with -Apply to modify boot settings." -ForegroundColor Green
    exit 0
}

Write-Host "`n=== Applying Timer Configuration ===" -ForegroundColor Cyan

if ($HasPlatformClock) {
    Write-Host "Removing explicit 'useplatformclock' override..." -ForegroundColor Green
    bcdedit /deletevalue useplatformclock
} else {
    Write-Host "Skipping 'useplatformclock' removal (not present in current BCD)." -ForegroundColor Yellow
}

Write-Host "Setting 'disabledynamictick yes'..." -ForegroundColor Green
bcdedit /set disabledynamictick yes

Write-Host "`n=== Post-Change Verification ===" -ForegroundColor Cyan
bcdedit /enum "{current}" | Select-String -Pattern "useplatformclock|disabledynamictick|tscsyncpolicy"
Write-Host "`nDone. A system reboot is required for BCD changes to take effect." -ForegroundColor Yellow
