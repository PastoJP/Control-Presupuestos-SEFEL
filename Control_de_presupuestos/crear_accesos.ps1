# Accesos para el usuario actual; no requiere privilegios administrativos.
$ErrorActionPreference = 'Stop'
$escritorio = [Environment]::GetFolderPath('Desktop')
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'SEFEL'
New-Item -ItemType Directory -Force -Path $menu | Out-Null
$shell = New-Object -ComObject WScript.Shell
$opciones = @{ 'SEFEL - Servidor' = 'Abrir_SEFEL.bat'; 'SEFEL - Cliente' = 'Abrir_Cliente.bat'; 'SEFEL - Recuperacion local' = 'Respaldos_SEFEL.bat' }
foreach ($carpeta in @($escritorio,$menu)) {
    foreach ($nombre in $opciones.Keys) {
        $link = $shell.CreateShortcut((Join-Path $carpeta ($nombre + '.lnk')))
        $link.TargetPath = Join-Path $PSScriptRoot $opciones[$nombre]
        $link.WorkingDirectory = $PSScriptRoot
        $link.Save()
    }
}
