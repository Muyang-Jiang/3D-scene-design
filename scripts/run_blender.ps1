param(
    [string]$Script,
    [string]$BlenderPath = $env:BLENDER_EXE,
    [ValidateSet('demo','island','coast','silvergrass')]
    [string]$Project = 'demo'
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
if (-not $Script) {
    $entry = if ($Project -eq 'demo') { 'create_demo_scene' } else { $Project }
    $Script = Join-Path $repo "projects\$Project\scripts\$entry.py"
} elseif ($PSBoundParameters.ContainsKey('Project')) {
    throw 'Use either -Project or -Script.'
} elseif (-not (Test-Path -LiteralPath $Script) -and
          (Split-Path -Parent $Script) -in @('.\scripts','./scripts','scripts',$PSScriptRoot)) {
    # Resolve old scripts/<name>.py commands after the project split.
    $name = Split-Path -Leaf $Script
    $matchesFound = @(Get-ChildItem -Path "$repo\projects\*\scripts\*.py" -File |
        Where-Object { $_.Name -eq $name })
    if ($matchesFound.Count -eq 1) { $Script = $matchesFound[0].FullName }
}

if (-not $BlenderPath) {
    $command = Get-Command blender.exe -ErrorAction SilentlyContinue
    if ($command) {
        $BlenderPath = $command.Source
    } else {
        $BlenderPath = Join-Path $env:ProgramFiles 'Blender Foundation\Blender 5.2\blender.exe'
    }
}

if (-not (Test-Path -LiteralPath $BlenderPath -PathType Leaf)) {
    throw 'Blender executable not found. Set BLENDER_EXE or pass -BlenderPath.'
}

$scriptPath = (Resolve-Path -LiteralPath $Script).Path

$previousUserResources = $env:BLENDER_USER_RESOURCES
try {
    $env:BLENDER_USER_RESOURCES = Join-Path (Split-Path -Parent $PSScriptRoot) '.blender'
    & $BlenderPath --background --factory-startup --python-exit-code 1 --python $scriptPath
    $exitCode = $LASTEXITCODE
} finally {
    $env:BLENDER_USER_RESOURCES = $previousUserResources
}

exit $exitCode
