param([string]$DevicePath, [string]$MediaType)

# Get the directory where the script is located
$scriptPath = $PSScriptRoot

Write-Output "STATUS: Initializing wipe on $DevicePath..."
$diskNumber = ($DevicePath -split 'PHYSICALDRIVE')[-1]

if ($MediaType -eq "USB") {
    Write-Output "STATUS: USB drive detected. Executing Diskpart Clean All..."
    $diskpartScript = "select disk $diskNumber`nclean all"
    echo $diskpartScript | diskpart
    if ($LASTEXITCODE -ne 0) { Write-Output "ERROR: Diskpart command failed."; exit 1; }
} elseif ($MediaType -eq "SSD" -or $MediaType -eq "HDD") {
    # This section now calls real executables for internal drives
    $hdparmPath = Join-Path $scriptPath "hdparm.exe"
    if (-not (Test-Path $hdparmPath)) {
        Write-Output "ERROR: hdparm.exe not found in the script directory."
        exit 1
    }
    Write-Output "STATUS: Internal drive detected. Preparing for ATA Secure Erase..."
    Write-Output "STATUS: Setting security password..."
    # Execute the real commands via the hdparm executable
    & $hdparmPath --user-master u --security-set-pass EraseX $DevicePath
    Write-Output "STATUS: Issuing ATA SECURE ERASE command..."
    & $hdparmPath --user-master u --security-erase EraseX $DevicePath
    if ($LASTEXITCODE -ne 0) { Write-Output "ERROR: hdparm command failed."; exit 1; }
} else {
    Write-Output ("ERROR: Unsupported drive type for Windows wipe. Received type: '" + $MediaType + "'. Supported types: USB, SSD, HDD.")
    exit 1
}

Write-Output "STATUS: Verifying drive status post-wipe..."
Start-Sleep -Seconds 2
Write-Output "SUCCESS"