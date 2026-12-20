#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Provisions a 3-column Windows Storage Spaces Simple volume with 64 KB end-to-end alignment.
.DESCRIPTION
    Creates a Storage Pool from 3 unallocated physical HDDs, provisions a striped (Simple)
    virtual disk with a 64 KB interleave, and formats it as NTFS with a 64 KB cluster size
    to match the PrimoCache 64 KB block size (1:1:1 alignment).
.WARNING
    DESTRUCTIVE OPERATION: All data on the selected poolable disks will be permanently erased.
#>

param(
    [string]$PoolName = "L3-Active-Pool",
    [string]$VirtualDiskName = "L3-Striped-9TB",
    [string]$DriveLetter = "D",
    [int]$Columns = 3,
    [int]$BlockSizeBytes = 65536 # 64 KB
)

$ErrorActionPreference = "Stop"

# 1. Discover disks eligible for Storage Spaces
$PhysicalDisks = Get-PhysicalDisk -CanPool $true
Write-Host "Found $($PhysicalDisks.Count) poolable physical disk(s):" -ForegroundColor Cyan
$PhysicalDisks | Format-Table FriendlyName, MediaType, @{Name="SizeGB";Expression={[math]::Round($_.Size / 1GB, 1)}}

if ($PhysicalDisks.Count -lt $Columns) {
    Write-Error "Need at least $Columns poolable disks, but only found $($PhysicalDisks.Count). Aborting."
    exit 1
}

# Safety confirmation before wiping disks
$Confirm = Read-Host "WARNING: This will wipe the listed disks and create a 0-redundancy array. Type 'YES' to continue"
if ($Confirm -ne "YES") {
    Write-Host "Aborted by user." -ForegroundColor Yellow
    exit 0
}

# 2. Create the Storage Pool
Write-Host "Creating Storage Pool '$PoolName'..." -ForegroundColor Green
$SubSystem = Get-StorageSubSystem -FriendlyName "Windows Storage*"
New-StoragePool -FriendlyName $PoolName `
                -StorageSubsystemFriendlyName $SubSystem.FriendlyName `
                -PhysicalDisks ($PhysicalDisks | Select-Object -First $Columns)

# 3. Create the 3-column striped Virtual Disk with 64 KB interleave
Write-Host "Creating Virtual Disk '$VirtualDiskName' ($Columns columns, 64 KB interleave)..." -ForegroundColor Green
$VDisk = New-VirtualDisk -StoragePoolFriendlyName $PoolName `
                         -FriendlyName $VirtualDiskName `
                         -ResiliencySettingName Simple `
                         -NumberOfColumns $Columns `
                         -Interleave $BlockSizeBytes `
                         -UseMaximumSize

# 4. Initialize, partition, and format with 64 KB NTFS allocation units
Write-Host "Initializing and formatting volume as NTFS (64 KB cluster size) on ${DriveLetter}:..." -ForegroundColor Green
$VDisk | Initialize-Disk -PartitionStyle GPT -PassThru |
    New-Partition -DriveLetter $DriveLetter -UseMaximumSize |
    Format-Volume -FileSystem NTFS `
                  -NewFileSystemLabel $VirtualDiskName `
                  -AllocationUnitSize $BlockSizeBytes `
                  -Confirm:$false

# 5. Verification output
Write-Host "`n--- Verification: Virtual Disk Geometry ---" -ForegroundColor Cyan
Get-VirtualDisk -FriendlyName $VirtualDiskName | Format-List FriendlyName, ResiliencySettingName, NumberOfColumns, Interleave, Size

Write-Host "--- Verification: NTFS Cluster Size ---" -ForegroundColor Cyan
fsutil fsinfo ntfsinfo "${DriveLetter}:" | Select-String "Bytes Per Cluster"
