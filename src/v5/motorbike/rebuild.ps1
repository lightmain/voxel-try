param(
    [switch]$Preview,
    [int]$Samples = 32,
    [string]$Blender = 'D:\apps\office\blender\blender.exe',
    [string]$Conda = 'D:\apps\develop\Anaconda\Scripts\conda.exe',
    [string]$EnvName = 'utils'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
Push-Location $root
try {
    & $Blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/build.py
    & $Blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/voxelize.py
    & $Blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/parts.py
    & $Conda run -n $EnvName python src/v5/motorbike/verify.py
    if ($Preview) {
        & $Blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/render.py -- --samples $Samples --closeups
        & $Blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/render.py -- --source --samples 16
        & $Blender --background --factory-startup --python-exit-code 1 --python src/v5/motorbike/render.py -- --parts --samples 16
        & $Conda run -n $EnvName python src/v5/motorbike/compare_ref.py
    }
} finally {
    Pop-Location
}
