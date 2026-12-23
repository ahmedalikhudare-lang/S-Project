@echo off
rem Builds the RED ROOMS map inside the Unreal project. Another project folder can be dropped on this file.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Tools\build_map.ps1" "%~1"
