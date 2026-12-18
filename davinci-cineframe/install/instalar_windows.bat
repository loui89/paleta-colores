@echo off
REM Instala CineFrame HUD como Efecto de Fusion en DaVinci Resolve (Windows).
set "DEST=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Effects\CineFrame"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "%~dp0..\CineFrame HUD.setting" "%DEST%\"
echo Instalado en: %DEST%
echo Reinicia DaVinci Resolve.
pause
