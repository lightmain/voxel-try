# Run in PowerShell 7. Keep all weights outside Git.
param([switch]$ModelScope, [ValidateSet('mini','mv','base','parts','background','decoder','trellis')]

      [string[]]$Models = @('mini','mv','base','parts','background','decoder','trellis'))
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../build/v2/ai'))
$catalog = @{
    mini = @('tencent/Hunyuan3D-2mini','hunyuan3d-dit-v2-mini')
    mv = @('tencent/Hunyuan3D-2mv','hunyuan3d-dit-v2-mv')
    base = @('tencent/Hunyuan3D-2','hunyuan3d-dit-v2-0')
    parts = @('wgsxm/PartCrafter','PartCrafter/pretrained_weights/PartCrafter')
    background = @('briaai/RMBG-1.4','PartCrafter/pretrained_weights/RMBG-1.4')
    decoder = @('microsoft/TRELLIS-image-large','TRELLIS.2-4B/microsoft/TRELLIS-image-large')
    trellis = @('microsoft/TRELLIS.2-4B','TRELLIS.2-4B')
}
$failed = @()
foreach ($key in $Models) {
    try {
        $id,$folder = $catalog[$key]
        $json = curl.exe -fsSL --proto '=https' --retry 4 --retry-all-errors --max-time 35 "https://huggingface.co/api/models/${id}?blobs=true"
        if ($LASTEXITCODE) { throw "Model metadata unavailable" }
        $info = $json | ConvertFrom-Json
        if ($info.sha -notmatch '^[a-f0-9]{40}$') { throw "Invalid revision" }
        $files = foreach ($file in $info.siblings) {
            $path = $file.rfilename
            if ($path -notmatch '^[a-zA-Z0-9_./-]+$' -or $path.Contains('..') -or $path.StartsWith('/')) { continue }
            if ($key -in 'mini','mv','base') {
                if ($path -in "$folder/config.yaml","$folder/model.fp16.safetensors") { $file }
            } elseif ($key -eq 'decoder') {
                if ($path -match '^ckpts/ss_dec_conv3d_16l8_fp16\.(json|safetensors)$') { $file }
            } elseif ($path -match '\.(json|safetensors)$' -or ($key -eq 'background' -and $path -in 'briarmbg.py','MyConfig.py','MyPipe.py')) { $file }
        }
        if (!($files.rfilename -match 'safetensors$')) { throw 'No weights listed' }
        foreach ($file in ($files | Sort-Object size)) {
            $path = $file.rfilename
            $local = if ($key -in 'mini','mv','base') { "weights/$path" } else { "$folder/$path" }
            $dest = Join-Path $root $local
            New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
            Write-Output "$key $path $($file.size)"
            $tmp = "$dest.partial"
            if (Test-Path -LiteralPath $dest) {
                $tmp = $dest
            } elseif (!(Test-Path -LiteralPath $tmp) -or (Get-Item $tmp).Length -lt $file.size) {
                $url = "https://huggingface.co/$id/resolve/$($info.sha)/$path"
                if ($ModelScope -and $file.lfs.sha256 -and $key -in 'trellis','base','background') {
                    $repo = if ($key -eq 'base') { 'Tencent-Hunyuan/Hunyuan3D-2' } else { $id }
                    $url = "https://modelscope.cn/models/$repo/resolve/master/$path"
                }
                for ($attempt=1; $attempt -le 5; $attempt++) {
                    curl.exe -fsSL --proto '=https' --connect-timeout 25 --speed-limit 100000 --speed-time 90 -C - -o $tmp $url
                    if (!$LASTEXITCODE) { break }
                    if ($attempt -eq 5) { throw "curl $LASTEXITCODE on $path" }
                    Start-Sleep -Seconds 3
                }
            }
            if ((Get-Item $tmp).Length -ne $file.size) { throw "Size mismatch $path" }
            if ($file.lfs.sha256 -and (Get-FileHash $tmp).Hash -ne $file.lfs.sha256) { throw "SHA256 mismatch $path" }
            if ($tmp -ne $dest) { Move-Item -LiteralPath $tmp -Destination $dest }
        }
        Write-Output "Verified $id $($info.sha)"
    } catch {
        Write-Warning "$key $_"
        $failed += $key
    }
}
if ($failed.Count) { throw "Incomplete: $failed" }
