param([string]$DevicePath)
try {
    # Debug output removed for clean JSON parsing
    $diskNumber = ($DevicePath -split 'PHYSICALDRIVE')[-1]
    $allDisks = Get-PhysicalDisk
    $disk = $allDisks | Where-Object { $_.DeviceId -eq $diskNumber }
    if (-not $disk) {
        Write-Output ('{"error": "No physical disk found for DeviceId ' + $diskNumber + ' (from DevicePath ' + $DevicePath + ')"}')
        exit 1
    }
    $outputObject = [PSCustomObject]@{
        Model        = $disk.Model
        SerialNumber = $disk.SerialNumber
        PowerOnHours = 'N/A'
        DeviceId     = $disk.DeviceId
    }
    try {
        $reliability = Get-StorageReliabilityCounter -PhysicalDisk $disk
        if ($reliability) {
            $outputObject.PowerOnHours = $reliability.PowerOnHours
        }
    } catch {
        # Keep the default 'N/A' if the counter fails
    }
    $output = $outputObject | ConvertTo-Json -Compress
    Write-Output $output
} catch {
    Write-Output ('{"error": "Exception: ' + $_.Exception.Message + ' (DevicePath: ' + $DevicePath + ')"}')
    exit 1
}