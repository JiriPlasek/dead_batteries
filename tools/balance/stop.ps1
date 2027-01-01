# powershell -File tools/balance/stop.ps1 <snapshot>: stops a series of one's own (series.sh, bosses.sh) and the copies of the game
# it runs, and nothing else. xargs goes first, or it starts the next ones.
param([string]$snap)
$all = Get-CimInstance Win32_Process
$heads = $all | Where-Object { $_.Name -in @('sh.exe', 'bash.exe') -and $_.CommandLine -match "(boss3|bal3|series|bosses)\.sh`"? $snap " }
foreach ($h in $heads) {
	$all | Where-Object { $_.Name -eq 'xargs.exe' -and [Math]::Abs(($_.CreationDate - $h.CreationDate).TotalSeconds) -lt 2.5 } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false -ErrorAction SilentlyContinue }
	Stop-Process -Id $h.ProcessId -Force -Confirm:$false -ErrorAction SilentlyContinue
}
Start-Sleep -Milliseconds 400
$k = Get-CimInstance Win32_Process | Where-Object { ($_.Name -like 'Godot*' -or $_.Name -eq 'hidden_run.exe') -and $_.CommandLine -match "snap[/\\]$snap[/\\]" }
$k | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false -ErrorAction SilentlyContinue }
"$(@($heads).Count) series, $(@($k).Count) processes of $snap stopped"
