$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$stage = Join-Path ([IO.Path]::GetTempPath()) ('p1v5-replay-' + [guid]::NewGuid())
$src = Join-Path $stage 'src/fourgraph'
$tests = Join-Path $stage 'tests'
New-Item -ItemType Directory -Path $src,$tests -Force | Out-Null
Copy-Item "$repo/src/fourgraph/p1_v5*.py","$repo/src/fourgraph/__init__.py","$repo/src/fourgraph/partial_graph.py" $src
Copy-Item "$repo/tests/test_p1_v5_*.py" $tests
Push-Location $stage
$oldPath = $env:PYTHONPATH
$oldPlugins = $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD
$oldUserSite = $env:PYTHONNOUSERSITE
try {
    $env:PYTHONPATH = Join-Path $stage 'src'
    $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
    $env:PYTHONNOUSERSITE = '1'
    Write-Output "Fixture-only staging: $stage"
    conda run -n cau python -m pytest -o addopts= -q -s
    if ($LASTEXITCODE -ne 0) { throw "Fixture replay failed: $LASTEXITCODE" }
} finally {
    $env:PYTHONPATH = $oldPath
    $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = $oldPlugins
    $env:PYTHONNOUSERSITE = $oldUserSite
    Pop-Location
}
