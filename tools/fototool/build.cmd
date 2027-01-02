@echo off
rem builds ShinkansenFototool.exe with the C# compiler of the .NET Framework, which is part of Windows; build.cmd [output file]
cd /d "%~dp0"
set OUT=%~1
if "%OUT%"=="" set OUT=ShinkansenFototool.exe
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /optimize+ /warn:4 /target:winexe /platform:anycpu /win32icon:fototool.ico /win32manifest:fototool.manifest /r:System.Windows.Forms.dll,System.Drawing.dll "/out:%OUT%" fototool.cs
