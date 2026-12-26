param(
    [Parameter(Mandatory=$true)][string]$Folder,
    [Parameter(Mandatory=$true)][string]$Inventory
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-AxiPortableDigest([byte[]]$Bytes) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($Bytes)).Replace('-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Get-AxiPortableAttributes([string]$FileName) {
    $flags = [IO.File]::GetAttributes($FileName)
    if (($flags -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'link' }
    return $flags
}

try {
    if ($Inventory -notmatch '\A[0-9A-Fa-f]{64}\z') { throw 'digest' }
    if ($Folder -notmatch '^[a-zA-Z]:[\\/]') { throw 'local path' }
    $root = [IO.Path]::GetFullPath($Folder).TrimEnd('\')
    if ($root.Length -lt 4) { throw 'folder' }
    $disk = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($root))
    if ($disk.DriveType -notin @([IO.DriveType]::Removable,[IO.DriveType]::Fixed)) { throw 'volume' }
    $parent = [IO.Path]::GetPathRoot($root)
    foreach ($component in $root.Substring($parent.Length).Split('\')) {
        $parent = [IO.Path]::Combine($parent,$component)
        $null = Get-AxiPortableAttributes $parent
    }
    $index = [IO.Path]::Combine($root,'inventory.json')
    $null = Get-AxiPortableAttributes $index
    if ([IO.FileInfo]::new($index).Length -gt 8388608) { throw 'inventory size' }
    $raw = [IO.File]::ReadAllBytes($index)
    if ((Get-AxiPortableDigest $raw) -ne $Inventory) { throw 'inventory changed' }
    $manifest = [Text.Encoding]::UTF8.GetString($raw) | ConvertFrom-Json
    $expected = [Collections.Generic.Dictionary[string,string]]::new([StringComparer]::Ordinal)
    foreach ($item in $manifest.files.PSObject.Properties) {
        if ($item.Value -cnotmatch '\A[0-9a-f]{64}\z') { throw 'entry' }
        $expected.Add($item.Name,$item.Value)
    }
    $total = $expected.Count
    if ($total -eq 0) { throw 'empty' }
    $todo = [Collections.Generic.Stack[string]]::new()
    $todo.Push($root)
    while ($todo.Count -gt 0) {
        $directory = $todo.Pop()
        foreach ($entry in [IO.Directory]::EnumerateFileSystemEntries($directory)) {
            $flags = Get-AxiPortableAttributes $entry
            $relative = $entry.Substring($root.Length+1).Replace('\','/')
            if (($flags -band [IO.FileAttributes]::Directory) -ne 0) {
                if ($relative -cne '.axi') { $todo.Push($entry) }
                continue
            }
            if ($relative -ceq 'inventory.json') { continue }
            if (-not $expected.ContainsKey($relative)) { throw 'extra file' }
            $sha = [Security.Cryptography.SHA256]::Create()
            try {
                $stream = [IO.File]::OpenRead($entry)
                try { $actual = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
                finally { $stream.Dispose() }
            } finally { $sha.Dispose() }
            if ($actual -cne $expected[$relative]) { throw 'mismatch' }
            $null = $expected.Remove($relative)
        }
    }
    if ($expected.Count -ne 0) { throw 'missing' }
    [ordered]@{status='VERIFIED'; files=$total; inventory=$Inventory.ToLowerInvariant()} | ConvertTo-Json -Compress
} catch {
    [ordered]@{status='HOLD'; reason='portable_inventory_failed'} | ConvertTo-Json -Compress
    exit 3
}
