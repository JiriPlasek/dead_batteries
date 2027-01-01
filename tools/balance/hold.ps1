# powershell -File tools/balance/hold.ps1 <snapshot> [-go]: lets the copies of the game of a series stand still, so that something
# that needs the computer for itself can run (the network tests), and lets them go on with -go. Only those of that snapshot.
param([string]$snap, [switch]$go)
Add-Type -Namespace Win -Name Nt -MemberDefinition '[DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr h); [DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr h);'
$k = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'Godot*' -and $_.CommandLine -match "snap[/\\]$snap[/\\]" })
foreach ($p in $k) {
	$h = (Get-Process -Id $p.ProcessId).Handle
	if ($go) { [void][Win.Nt]::NtResumeProcess($h) } else { [void][Win.Nt]::NtSuspendProcess($h) }
}
"$($k.Count) processes of $snap $(if ($go) { 'go on' } else { 'stand still' })"
