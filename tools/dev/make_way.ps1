# While somebody plays the game on this machine, our own renders and tests get out of the way.
# Only touches windowless Blender runs, the project's own Python and Godot runs, and only their priority.
param([int]$Minutes = 120)
$end = (Get-Date).AddMinutes($Minutes)
$venv = (Split-Path (Split-Path $PSScriptRoot)) + '\.cache\venv\*'
while ((Get-Date) -lt $end) {
    if (Get-Process DeadBatteries -ErrorAction SilentlyContinue) {
        $all = Get-CimInstance Win32_Process -Filter "Name='blender.exe' or Name='python.exe' or Name like 'Godot%'"
        $ours = @{}
        foreach ($p in $all) {
            $blender = $p.Name -eq 'blender.exe' -and $p.CommandLine -match '\s(-b|--background)\s'
            $python = $p.Name -eq 'python.exe' -and $p.ExecutablePath -like $venv
            $godot = $p.Name -like 'Godot*' -and $p.CommandLine -match '--dev-script|--headless'
            if ($blender -or $python -or $godot) { $ours[$p.ProcessId] = $true }
        }
        # The project's Python starts a second one that does the work.
        foreach ($p in $all) { if ($p.Name -eq 'python.exe' -and $ours[$p.ParentProcessId]) { $ours[$p.ProcessId] = $true } }
        foreach ($id in $ours.Keys) {
            try { $q = Get-Process -Id $id -ErrorAction Stop; if ($q.PriorityClass -ne 'Idle') { $q.PriorityClass = 'Idle' } } catch {}
        }
    }
    Start-Sleep -Seconds 5
}
