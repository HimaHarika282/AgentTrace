[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$Report,
    [string]$BandPath
)
$ErrorActionPreference = "Stop"
$file = Get-Item -LiteralPath $Report
if ($file.Extension -ne ".md" -or (Get-Content -LiteralPath $file.FullName -TotalCount 1) -ne "# AgentTrace review") {
    throw "Choose the Markdown review exported from Evaluation."
}
if ($BandPath) {
    $exe = Get-Item -LiteralPath $BandPath
    if ($exe.Extension -ne ".exe") { throw "Choose your installed Band Desktop executable." }
    $target = $exe.FullName
} else {
    $band = @(Get-StartApps | Where-Object { $_.Name -in "Band Desktop","Band AI","Band" })
    if ($band.Count -ne 1) { throw "Install Band Desktop or specify its executable with -BandPath." }
    $target = "shell:AppsFolder\$($band[0].AppID)"
}
if ($PSCmdlet.ShouldProcess($target, "Open Band Desktop and select the local review in Explorer")) {
    Start-Process -FilePath $target
    Start-Process -FilePath explorer.exe -ArgumentList ('/select,"{0}"' -f $file.FullName)
    Write-Output "Review the selected file before attaching it to your intended room. Nothing was sent."
}
