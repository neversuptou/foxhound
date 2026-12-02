@echo off
rem usage: build.bat [release|diag]
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
set PATH=%USERPROFILE%\.cargo\bin;%PATH%
cd /d F:\mine\foxhound
if "%1"=="diag" (
  cargo build --profile diag -p victory --features diagnostics
) else (
  cargo build --release -p victory
)
