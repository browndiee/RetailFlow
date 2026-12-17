# Download public Microsoft schemas only, never send the contents of the report.
$ErrorActionPreference = 'Stop'
$cache = Join-Path $PSScriptRoot '../artifacts/schemas'
[void][IO.Directory]::CreateDirectory($cache)
$base = 'https://developer.microsoft.com/json-schemas/fabric/'
$queue = [System.Collections.Generic.Queue[string]]::new()
foreach ($s in @('pbip/pbipProperties/1.0.0','item/report/definitionProperties/2.0.0',
    'item/semanticModel/definitionProperties/1.0.0','item/report/definition/versionMetadata/1.0.0',
    'item/report/definition/report/2.0.0','item/report/definition/pagesMetadata/1.0.0',
    'item/report/definition/page/2.0.0','item/report/definition/visualContainer/2.2.0')) {
    $queue.Enqueue("$base$s/schema.json")
}
$seen = @{}
while ($queue.Count) {
    $url = $queue.Dequeue()
    if ($seen.ContainsKey($url)) { continue }
    $seen[$url]=$true
    if (!$url.StartsWith($base)) { throw "Unexpected schema host: $url" }
    $path = Join-Path $cache ($url.Substring($base.Length).Replace('/','_'))
    if (!(Test-Path -LiteralPath $path)) {
        Write-Output $url
        try { Invoke-WebRequest -Uri $url -UseBasicParsing -OutFile $path -TimeoutSec 25 }
        catch { Write-Warning $_.Exception.Message; continue }
    }
    $content = Get-Content -Raw -Encoding utf8 -LiteralPath $path
    foreach ($item in [regex]::Matches($content,'"\$ref"\s*:\s*"([^"#]+)')) {
        $queue.Enqueue(([uri]::new([uri]$url,$item.Groups[1].Value)).AbsoluteUri)
    }
}
