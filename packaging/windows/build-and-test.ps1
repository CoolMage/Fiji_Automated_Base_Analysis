$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/../.."
$version = python -c "from fiji_automated_analysis import __version__; print(__version__)"
$registered = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{B139930C-348D-43B9-B5C8-F3BE845A451A}_is1'
if (Test-Path $registered) { throw 'Use a clean Windows user account for the installation test.' }
$compiler = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6/ISCC.exe'
& $compiler "/DAppVersion=$version" "$PSScriptRoot/FijiAutomatedBaseAnalysis.iss"
if ($LASTEXITCODE) { throw 'Inno Setup compilation failed' }

$installer = (Resolve-Path "release/Fiji-Automated-Base-Analysis-$version-Setup-x64.exe").Path
$target = Join-Path ([System.IO.Path]::GetTempPath()) ("FABA check " + [guid]::NewGuid())
function Run-Checked($file, $arguments) {
    $proc = Start-Process -FilePath $file -ArgumentList $arguments -Wait -PassThru
    if ($proc.ExitCode -ne 0) { throw "$file failed with exit code $($proc.ExitCode)" }
}

# Use a clean runner to exercise the same per-user install, repair and uninstall paths.
Run-Checked $installer "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$target`""
if (-not (Test-Path $registered)) { throw 'Per-user uninstall entry is missing' }
Run-Checked "$target/FijiAutomatedBaseAnalysis.exe" '--check-install'
Write-Host 'PASS: installed for the current user, launched GUI and loaded bundled ROI macro.'
$sample = Join-Path $target 'test-user-data.csv'
Set-Content $sample 'preserve me'
Run-Checked $installer "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=`"$target`""
Run-Checked "$target/unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
if (Test-Path "$target/FijiAutomatedBaseAnalysis.exe") { throw 'Uninstall left the executable behind' }
if ((Get-Content $sample) -ne 'preserve me') { throw 'Uninstall removed the test user data' }
if (Test-Path $registered) { throw 'Uninstall left the registration behind' }
Write-Host 'PASS: reinstalled, uninstalled, removed executable and registration, retained user CSV.'
Remove-Item $sample
Write-Host "Installer SHA256: $((Get-FileHash $installer -Algorithm SHA256).Hash)"
