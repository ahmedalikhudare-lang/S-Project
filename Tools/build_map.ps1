param([string]$Project = "")
Add-Type -AssemblyName System.Windows.Forms
function Stop-With($Text) { [void][System.Windows.Forms.MessageBox]::Show($Text, "RED ROOMS"); exit 1 }

$Here = Split-Path -Parent $PSScriptRoot
if (-not $Project) { $Project = "D:\fivenightatdarkweb 5.8\fnadw" }
$File = Get-ChildItem -LiteralPath $Project -Filter *.uproject -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $File) { Stop-With "ما لقيت المشروع في:`n$Project`n`nاسحب مجلد المشروع وافلته على BuildMap.bat" }
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { Stop-With "Unreal مفتوح. احفظ شغلك بـ Ctrl+S، اقفله، وشغّل الملف مرة ثانية." }

# where Unreal 5.8 is: Epic's own list first, then the registered builds, then the usual folders
$Places = @()
$List = Join-Path $env:ProgramData "Epic\UnrealEngineLauncher\LauncherInstalled.dat"
if (Test-Path -LiteralPath $List) {
    $Places += (Get-Content -LiteralPath $List -Raw | ConvertFrom-Json).InstallationList | Where-Object { $_.AppName -eq "UE_5.8" } | ForEach-Object { $_.InstallLocation }
}
$Builds = Get-ItemProperty "HKCU:\Software\Epic Games\Unreal Engine\Builds" -ErrorAction SilentlyContinue
if ($Builds) { $Places += $Builds.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" } | ForEach-Object { $_.Value } }
$Places += "C:\Program Files\Epic Games\UE_5.8", "D:\Epic Games\UE_5.8", "D:\New folder\UE_5.8", "D:\UE_5.8"
$Editor = $Places | Where-Object { $_ } | ForEach-Object { Join-Path $_ "Engine\Binaries\Win64\UnrealEditor.exe" } | Where-Object { Test-Path -LiteralPath $_ -ErrorAction SilentlyContinue } | Select-Object -First 1
if (-not $Editor) { Stop-With "ما لقيت Unreal 5.8 على هذا الجهاز." }

# copies only our own files; a startup script that belongs to someone else is never replaced
if ((Resolve-Path -LiteralPath $Project).Path.TrimEnd("\") -ne $Here.TrimEnd("\")) {
    $Python = Join-Path $Project "Content\Python"
    $Startup = Join-Path $Python "init_unreal.py"
    if ((Test-Path -LiteralPath $Startup) -and -not (Select-String -LiteralPath $Startup -Pattern "RED ROOMS" -Quiet)) {
        Stop-With "فيه ملف init_unreal.py ثاني في المشروع وما لمسته:`n$Startup"
    }
    $Tools = Join-Path $Project "Tools"
    New-Item -ItemType Directory -Force -Path $Python, $Tools | Out-Null
    Copy-Item -Path (Join-Path $Here "Content\Python\*") -Destination $Python -Recurse -Force -ErrorAction Stop
    Copy-Item -LiteralPath (Join-Path $Here "Tools\map_textures") -Destination $Tools -Recurse -Force -ErrorAction Stop
}

$env:RR_BUILD_MAP = "1"
Start-Process -FilePath $Editor -ArgumentList ('"{0}" -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities' -f $File.FullName)
