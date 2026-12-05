@echo off
rem usage: pgo-local.bat instrument | merge | use     (profile-guided build of victory.exe; see foxhound-perf-tuning)
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
set PATH=%USERPROFILE%\.cargo\bin;%PATH%
cd /d F:\mine\foxhound
for /f "delims=" %%i in ('rustc --print sysroot') do set SYSROOT=%%i
set PROFDATA=%SYSROOT%\lib\rustlib\x86_64-pc-windows-msvc\bin\llvm-profdata.exe
if "%1"=="instrument" (
  set RUSTFLAGS=-C target-cpu=x86-64-v3 -C profile-generate=F:\mine\foxhound\target\pgo-data --cfg pgo_instrumented --check-cfg=cfg(pgo_instrumented)
  cargo build --profile dist -p victory --target-dir F:\mine\foxhound\target\pgo-stage1 2>&1
)
if "%1"=="merge" (
  "%PROFDATA%" merge -o F:\mine\foxhound\target\pgo-merged.profdata F:\mine\foxhound\target\pgo-data 2>&1
)
if "%1"=="use" (
  set RUSTFLAGS=-C target-cpu=x86-64-v3 -C profile-use=F:\mine\foxhound\target\pgo-merged.profdata -C llvm-args=-pgo-warn-missing-function
  cargo build --profile dist -p victory --target-dir F:\mine\foxhound\target\pgo-use 2>&1
)
