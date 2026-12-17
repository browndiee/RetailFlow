# Optional local check in PowerShell 7.4+, using Microsoft's Tabular Object Model.
param(
    [string]$Library = (Join-Path $PSScriptRoot '../artifacts/tom/package/lib/net8.0'),
    [string]$Model = (Join-Path $PSScriptRoot '../powerbi/RetailFlow.SemanticModel/model.bim')
)
$ErrorActionPreference = 'Stop'
foreach ($file in (Get-ChildItem -LiteralPath $Library -Filter 'Microsoft.AnalysisServices*.dll')) {
    $signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '^CN=Microsoft Corporation,') {
        throw "Invalid Microsoft signature on $($file.Name)"
    }
    [void][Reflection.Assembly]::LoadFrom($file.FullName)
}
$content = Get-Content -LiteralPath $Model -Raw -Encoding utf8
$mode = [Microsoft.AnalysisServices.CompatibilityMode]::PowerBI
$db = [Microsoft.AnalysisServices.Tabular.JsonSerializer]::DeserializeDatabase($content, $null, $mode)
$measures = 0
foreach ($table in $db.Model.Tables) {
    $measures += $table.Measures.Count
    Write-Output "$($table.Name) - $($table.Columns.Count) columns, $($table.Measures.Count) measures"
}
if ($measures -ne 24 -or $db.Model.Tables.Count -ne 5 -or $db.Model.Relationships.Count -ne 4) {
    throw "Unexpected RetailFlow model structure"
}
Write-Output "TOM OK - $($db.Model.Relationships.Count) relationships and $measures measures."
