param(
    [string]$Blender = 'D:\App\Develop\Blender\blender.exe',
    [string]$Conda = 'D:\App\Develop\miniconda\Scripts\conda.exe',
    [switch]$Preview
)

$ErrorActionPreference = 'Stop'
function Invoke-ContourBlender {
    & $Blender --background --factory-startup --python-exit-code 1 --python @args
    if ($LASTEXITCODE -ne 0) { throw "Blender failed: $args" }
}

function Invoke-ContourPython {
    & $Conda run -n utils python @args
    if ($LASTEXITCODE -ne 0) { throw "Python failed: $args" }
}

Push-Location (Join-Path $PSScriptRoot '../..')
try {
    Invoke-ContourPython src/v6/clean.py
    Invoke-ContourBlender src/v6/scene.py
    if ($Preview) {
        Invoke-ContourBlender src/v6/detail.py
        Invoke-ContourBlender src/v4/render.py '--' --clip build/v6/V6.1-parts.blend --views
        Invoke-ContourBlender src/v4/render.py '--' --clip build/v6/V6.1-parts.blend
        Invoke-ContourBlender src/v4/render.py '--' --clip assets/v5/V5.1-parts.blend --preview-dir build/v6/original/preview
        Invoke-ContourPython src/v6/compare.py --blender $Blender
    }
}
finally {
    Pop-Location
}
