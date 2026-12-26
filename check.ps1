param([string]$Version)
$ErrorActionPreference = 'Continue'
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
"OS: $((Get-CimInstance Win32_OperatingSystem).Caption) build $($cv.CurrentBuild).$($cv.UBR)"
"PowerShell: $($PSVersionTable.PSVersion) $($PSVersionTable.PSEdition)"
"Console output encoding: $([Console]::OutputEncoding.WebName)"
$name = 'caf' + [char]0xE9 + ' demo'
$dir = Join-Path $env:RUNNER_TEMP ("ps" + $PSVersionTable.PSVersion.Major + "\" + $name)
New-Item -ItemType Directory -Path $dir | Out-Null
Set-Location -LiteralPath $dir
[IO.File]::WriteAllText((Join-Path $dir 'AGENTS.md'), "# Demo`n`nWrite a short greeting.`n", (New-Object Text.UTF8Encoding $false))
$codes = [ordered]@{}
py -3.12 --version; $codes['py -3.12 launcher'] = $LASTEXITCODE
python -m venv .venv; $codes['venv'] = $LASTEXITCODE
.\.venv\Scripts\python.exe -c "import sys,sysconfig;print(sys.version, sysconfig.get_platform())"
.\.venv\Scripts\python.exe -c "import sys;print('piped stdout encoding:', sys.stdout.encoding)"
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q "lintlang==$Version"; $codes['install'] = $LASTEXITCODE
.\.venv\Scripts\lintlang.exe --version; $codes['version'] = $LASTEXITCODE
.\.venv\Scripts\lintlang.exe scan AGENTS.md; $codes['scan'] = $LASTEXITCODE
.\.venv\Scripts\python.exe -m lintlang scan AGENTS.md; $codes['module scan'] = $LASTEXITCODE
.\.venv\Scripts\lintlang.exe scan AGENTS.md --format json > console.json; $codes['console json'] = $LASTEXITCODE
.\.venv\Scripts\python.exe -m lintlang scan AGENTS.md --format json > module.json; $codes['module json'] = $LASTEXITCODE
foreach ($f in 'console.json', 'module.json') {
  $b = [IO.File]::ReadAllBytes((Join-Path $dir $f))
  "$f bytes=$($b.Length) head=$(($b | Select-Object -First 4 | ForEach-Object { $_.ToString('X2') }) -join ' ')"
  try { $null = Get-Content -Raw $f | ConvertFrom-Json -ErrorAction Stop; "$f ConvertFrom-Json: OK" } catch { "$f ConvertFrom-Json: FAIL $_" }
}
python "$PSScriptRoot\compare.py"; $codes['compare'] = $LASTEXITCODE
'EXIT CODES'
$codes.GetEnumerator() | ForEach-Object { "  $($_.Key) = $($_.Value)" }
$bad = @($codes.GetEnumerator() | Where-Object { $_.Key -notlike 'py *' -and $_.Value -ne 0 })
if ($bad.Count) { exit 1 }
exit 0
