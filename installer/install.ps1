# Installs Marrow for the current user on Windows, without administrator rights:
#   irm https://raw.githubusercontent.com/jtwebman/marrow/main/installer/install.ps1 | iex
# $env:MARROW_VERSION picks a version and $env:MARROW_INSTALL_DIR a folder. $env:MARROW_REMOVE = 1 removes it again.

# All in a function, so that a download that's cut short does nothing, and nothing leaks into the session.
function Install-Marrow {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    $version = if ($env:MARROW_VERSION) { $env:MARROW_VERSION } else { '0.0.1' }
    $folder = if ($env:MARROW_INSTALL_DIR) { $env:MARROW_INSTALL_DIR } else { "$env:LOCALAPPDATA\Programs\Marrow" }
    $from = if ($env:MARROW_DOWNLOAD_URL) { $env:MARROW_DOWNLOAD_URL } else { "https://github.com/jtwebman/marrow/releases/download/v$version" }
    $ours = 'marrow.exe', 'vcruntime140.dll', 'LICENSE', 'licenses'

    function Set-UserPath([bool]$add) {
        $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
        try {
            $old = [string]$key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
            $parts = @($old -split ';' | Where-Object { $_ -and $_.TrimEnd('\') -ne $folder.TrimEnd('\') })
            if ($add) { $parts += $folder }
            $new = $parts -join ';'
            if ($new -eq $old.TrimEnd(';')) { return }
            $key.SetValue('Path', $new, 'ExpandString')
        } finally { $key.Close() }
        # Setting any variable this way tells open programs that the environment changed.
        [Environment]::SetEnvironmentVariable('MARROW_INSTALLER', $null, 'User')
    }

    if ($env:MARROW_REMOVE) {
        foreach ($name in $ours) { if (Test-Path "$folder\$name") { Remove-Item "$folder\$name" -Recurse -Force } }
        if (Test-Path $folder) { Get-ChildItem $folder -Filter '*.old' | Remove-Item -Force -ErrorAction SilentlyContinue }
        if ((Test-Path $folder) -and -not (Get-ChildItem $folder -Force)) { Remove-Item $folder }
        Set-UserPath $false
        Write-Host "Removed Marrow from $folder"
        return
    }

    if ($version -notmatch '^[0-9A-Za-z.-]+$') { throw "`"$version`" isn't a version" }
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Marrow needs a 64-bit Windows' }
    $cpu = Add-Type -PassThru -Name Cpu -Namespace MarrowInstaller -MemberDefinition '[DllImport("kernel32.dll")] public static extern bool IsProcessorFeaturePresent(uint feature);'
    if (-not $cpu::IsProcessorFeaturePresent(40)) { throw 'This processor is too old: Marrow needs AVX2 (Intel from 2013, AMD from 2015)' }

    $name = "marrow-$version-windows-x86_64"
    $work = Join-Path ([IO.Path]::GetTempPath()) "marrow-$([Guid]::NewGuid().ToString('N'))"
    New-Item -ItemType Directory $work | Out-Null
    try {
        Write-Host "Downloading Marrow $version"
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        foreach ($file in "$name.zip", 'SHA256SUMS') { (New-Object Net.WebClient).DownloadFile("$from/$file", "$work\$file") }
        $line = @(Get-Content "$work\SHA256SUMS" | Where-Object { ($_ -split '\s+\*?', 2)[1] -eq "$name.zip" })
        if ($line.Count -ne 1) { throw "$name.zip isn't in SHA256SUMS" }
        if ((Get-FileHash "$work\$name.zip" -Algorithm SHA256).Hash -ne ($line[0] -split '\s+')[0]) { throw 'The download is damaged: its checksum is wrong' }
        Expand-Archive "$work\$name.zip" $work
        & "$work\$name\marrow.exe" --version | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "The program doesn't start on this computer" }

        New-Item -ItemType Directory -Force $folder | Out-Null
        # A program that's running can't be written to, but it can be renamed.
        Get-ChildItem $folder -Filter '*.old' | Remove-Item -Force -ErrorAction SilentlyContinue
        foreach ($file in 'marrow.exe', 'vcruntime140.dll') {
            if (Test-Path "$folder\$file") { Move-Item "$folder\$file" "$folder\$file.$([Guid]::NewGuid().ToString('N')).old" }
        }
        Copy-Item "$work\$name\*" $folder -Recurse -Force
        Get-ChildItem $folder -Filter '*.old' | Remove-Item -Force -ErrorAction SilentlyContinue
    } finally { Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue }

    Set-UserPath $true
    if (-not ($env:Path -split ';' -contains $folder)) { $env:Path += ";$folder" }
    Write-Host "Installed $(& "$folder\marrow.exe" --version) in $folder"
    Write-Host 'Start with: marrow app.db'
}

Install-Marrow
