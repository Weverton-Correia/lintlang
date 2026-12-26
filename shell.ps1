param([string]$Version)
$ErrorActionPreference = 'Continue'
$rc = $Version -ne '0.10.0'; $script:bad = 0
function Check($n, $ok, $d) { if (-not $ok) { $script:bad++ }; "$(if ($ok) {'OK  '} else {'DIFF'}) $n | $d" }
"PowerShell $($PSVersionTable.PSVersion); system ANSI/OEM: $((Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\Nls\CodePage).ACP)/$((Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\Nls\CodePage).OEMCP)"
$dir = Join-Path $env:RUNNER_TEMP ("sh" + $PSVersionTable.PSVersion.Major + "\caf" + [char]0xE9 + " demo")
New-Item -ItemType Directory $dir | Out-Null; Set-Location -LiteralPath $dir
# Published RC guide, verbatim apart from the version
py -3.12 -m venv .rc
Check 'py -3.12 -m venv' ($LASTEXITCODE -eq 0) "exit $LASTEXITCODE"
.\.rc\Scripts\python.exe -m pip install --disable-pip-version-check -q "lintlang==$Version"
Check 'install' ($LASTEXITCODE -eq 0) "exit $LASTEXITCODE"
.\.rc\Scripts\python.exe -c "import sysconfig;print(sysconfig.get_platform())"
.\.rc\Scripts\lintlang.exe --version
Set-Content -Encoding utf8 AGENTS.md -Value '# Instructions','Always run tests','before shipping.'
Set-Content -Encoding utf8 CLAUDE.md -Value '# Instructions','Never run tests before shipping.'
.\.rc\Scripts\lintlang.exe scan AGENTS.md CLAUDE.md --orchestration --fail-on review
$want = [int]$rc; Check 'guide: original pair' ($LASTEXITCODE -eq $want) "exit $LASTEXITCODE, guide says $want"
$j = (.\.rc\Scripts\lintlang.exe scan AGENTS.md CLAUDE.md --orchestration --fail-on review --format json) -join "`n" | ConvertFrom-Json
Check 'guide: JSON rows' (@($j).Count -eq 2) "$(@($j).Count) rows, verdicts $(($j | ForEach-Object verdict) -join '/'), findings $(($j | ForEach-Object { @($_.structural_findings).Count }) -join '/')"
Set-Content -Encoding utf8 CLAUDE.md -Value '# Instructions','Always run tests before shipping.'
$null = .\.rc\Scripts\lintlang.exe scan AGENTS.md CLAUDE.md --orchestration --fail-on review
Check 'guide: corrected pair' ($LASTEXITCODE -eq 0) "exit $LASTEXITCODE, guide says 0"
if ($rc) {
  $o = .\.rc\Scripts\lintlang.exe scan AGENTS.md CLAUDE.md --orchestration --fail-on review --require-directive 'Keep logs private.'
  Check 'guide: require-directive' ($LASTEXITCODE -eq 1 -and ($o -join ' ') -match 'O4') "exit $LASTEXITCODE, guide says 1 with O4"
}
# Redirection under legacy console code pages
$name = 'a' + [char]0xE7 + [char]0xE3 + 'o.md'
[IO.File]::WriteAllText((Join-Path $dir $name), "# Demo`n`nWrite a short greeting.`n", (New-Object Text.UTF8Encoding $false))
foreach ($cp in 65001, 1252, 850, 437) {
  chcp.com $cp | Out-Null; [Console]::OutputEncoding = [Text.Encoding]::GetEncoding($cp)
  .\.rc\Scripts\lintlang.exe scan $name --format json > r.json; $e = $LASTEXITCODE
  $h = ([IO.File]::ReadAllBytes("$dir\r.json") | Select-Object -First 2 | ForEach-Object { $_.ToString('X2') }) -join ' '
  try { $f = @(Get-Content -Raw -Encoding $(if ($h -eq 'FF FE') {'unicode'} else {'utf8'}) r.json | ConvertFrom-Json)[0].file; $p = 'parses' } catch { $f = ''; $p = 'DOES NOT PARSE' }
  $codes = ($f.ToCharArray() | ForEach-Object { '{0:X4}' -f [int]$_ }) -join ' '
  Check "cp$cp `>` file" ($e -eq 0 -and $f -ceq $name) "exit $e, head $h, $p, name intact: $($f -ceq $name) [$codes]"
  cmd /c ".rc\Scripts\lintlang.exe scan $name --format json > c.json"; $e = $LASTEXITCODE
  $t = [IO.File]::ReadAllText("$dir\c.json", (New-Object Text.UTF8Encoding $false, $true)) | ConvertFrom-Json
  Check "cp$cp cmd.exe `>` file" ($e -eq 0 -and @($t)[0].file -ceq $name) "exit $e, valid UTF-8, name intact: $(@($t)[0].file -ceq $name)"
}
chcp.com 65001 | Out-Null; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
# Upgrade and removal
if ($rc) {
  py -3.12 -m venv .up; .\.up\Scripts\python.exe -m pip install --disable-pip-version-check -q lintlang==0.10.0
  .\.up\Scripts\python.exe -m pip install --disable-pip-version-check -q "lintlang==$Version"
  Check 'upgrade 0.10.0 to RC' ((.\.up\Scripts\lintlang.exe --version) -match [regex]::Escape($Version)) "exit $LASTEXITCODE"
  .\.up\Scripts\python.exe -m pip uninstall -y -q lintlang
  Check 'uninstall' (-not (Test-Path .\.up\Scripts\lintlang.exe)) "exit $LASTEXITCODE"
}
"DIFFS: $script:bad"
exit 0
