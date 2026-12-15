# Rebuild the V4.4 to V5.2 experiments from the saved V2-ultra and V4 sources.
param(
    [string]$Blender = 'D:\App\Develop\Blender\blender.exe',
    [string]$Conda = 'D:\App\Develop\miniconda\Scripts\conda.exe',
    [switch]$Resolution,
    [switch]$Preview,
    [switch]$DataOnly
)

$ErrorActionPreference = 'Stop'
if ($Preview -and $DataOnly) { throw 'Choose either -Preview or -DataOnly' }

function Invoke-WalkBlender {
    & $Blender --background --factory-startup --python-exit-code 1 --python @args
    if ($LASTEXITCODE -ne 0) { throw "Blender failed: $args" }
}

function Invoke-WalkPython {
    & $Conda run -n utils python @args
    if ($LASTEXITCODE -ne 0) { throw "Python failed: $args" }
}

Push-Location (Join-Path $PSScriptRoot '../..')
try {
    if ($Resolution) {
        Invoke-WalkPython src/v5/resolution.py
        if ($DataOnly) { return }
        foreach ($height in 96,64,40) {
            $folder = "build/v5/resolution/$height"
            Invoke-WalkBlender src/v4/voxels.py '--' --clip "V5.2-$height" "$folder/walk.npz"
            if ($Preview) {
                $scene = "$folder/V5.2-$height-walk.blend"
                Invoke-WalkBlender src/v4/render.py '--' --clip $scene --views
                Invoke-WalkBlender src/v4/render.py '--' --clip $scene
            }
        }
        if ($Preview) {
            Invoke-WalkBlender src/v4/render.py '--' --clip assets/v5/V5.2-walk.blend --preview-dir build/v5/hybrid/preview
            Invoke-WalkPython src/v5/compare.py --resolution --blender $Blender
        }
        return
    }
    Invoke-WalkPython src/v4/stabilize.py
    Invoke-WalkPython src/v4/cadence.py
    Invoke-WalkBlender src/v5/parts.py
    Invoke-WalkPython src/v5/grid.py
    $clips = [ordered]@{
        'V4.4'    = 'build/v4/stable'
        'V4.5-8'  = 'build/v4/poses8'
        'V4.5-12' = 'build/v4/poses12'
        'V5.1'    = 'build/v5/rigid'
        'V5.2'    = 'build/v5/hybrid'
    }
    $paths = $clips.Values | ForEach-Object { "$_/walk.npz" }
    Invoke-WalkPython src/v5/measure.py assets/v4/walk.npz @paths --json build/v5/metrics.json
    if (-not $DataOnly) {
        foreach ($version in $clips.Keys) {
            Invoke-WalkBlender src/v4/voxels.py '--' --clip $version "$($clips[$version])/walk.npz"
        }
    }
    if ($Preview) {
        Invoke-WalkBlender src/v4/render.py '--' --voxels --baseline
        $scenes = @('build/v5/free/V5.1-parts.blend')
        foreach ($version in 'V4.4','V5.1','V5.2') {
            $scenes += "$($clips[$version])/$version-walk.blend"
        }
        foreach ($scene in $scenes) {
            Invoke-WalkBlender src/v4/render.py '--' --clip $scene
            Invoke-WalkBlender src/v4/render.py '--' --clip $scene --views
        }
        Invoke-WalkPython src/v5/compare.py --blender $Blender
    }
}
finally {
    Pop-Location
}
