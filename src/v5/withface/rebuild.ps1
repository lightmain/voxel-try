param(
    [string]$Blender = 'blender.exe',
    [string]$Conda = 'D:\apps\develop\Anaconda\condabin\conda.bat',
    [switch]$Preview
)

$ErrorActionPreference = 'Stop'
function Invoke-FaceBuild([string]$Script, [string[]]$Options) {
    $File = Join-Path $PSScriptRoot $Script
    & $Blender --background --factory-startup --python-exit-code 1 --python $File -- @Options
    if ($LASTEXITCODE -ne 0) { throw "Failed to run $File $Options" }
}

foreach ($Style in 'withface','withface-anime') {
    $Flags = @()
    if ($Style -eq 'withface-anime') { $Flags += '--anime' }
    $BuildFlags = $Flags
    if ($Preview) { $BuildFlags += '--preview' }
    Invoke-FaceBuild 'build.py' $BuildFlags
    Invoke-FaceBuild 'build.py' ($Flags + '--grid')
    if ($Preview) {
        Invoke-FaceBuild 'render.py' $Flags
        Invoke-FaceBuild 'render.py' ($Flags + '--grid')
    }
}
if ($Preview) {
    & $Conda run -n utils python (Join-Path $PSScriptRoot 'report.py')
    if ($LASTEXITCODE -ne 0) { throw 'GIF export failed' }
}
