# PartCrafter imports torch_cluster for point-cloud encoding.
# Image inference uses the decoder only. Keep the dependency local to its caller.
$ErrorActionPreference = 'Stop'
$path = Join-Path $PSScriptRoot '../../build/v2/ai/PartCrafter/src/models/autoencoders/autoencoder_kl_triposg.py'
$source = Get-Content -LiteralPath $path -Raw
if ($source -match '(?m)^        from torch_cluster import fps') { return }
if ($source -notmatch '(?m)^from torch_cluster import fps' -or !$source.Contains('        sampled_indices = fps(')) {
    throw 'PartCrafter source changed, review import before patching'
}
$source = $source.Replace('from torch_cluster import fps','').Replace('        sampled_indices = fps(',
    "        from torch_cluster import fps`n        sampled_indices = fps(")
Set-Content -LiteralPath $path -Value $source -NoNewline -Encoding utf8
