param([string]$DevicePath)
try {
    $fs = [System.IO.File]::OpenRead($DevicePath)
    $buffer = New-Object byte[] (1024 * 1024 * 10) # Read first 10MB
    $fs.Read($buffer, 0, $buffer.Length) | Out-Null
    $fs.Close()
    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    $hash = $sha256.ComputeHash($buffer)
    [System.BitConverter]::ToString($hash).Replace("-", "").ToLower()
} catch {
    Write-Error "Error reading drive for hashing: $_"
    exit 1
}