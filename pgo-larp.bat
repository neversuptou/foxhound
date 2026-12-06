@echo off
rem usage: pgo-larp.bat plain | instrument | merge | use     (profile-guided build of larp.exe; same recipe as foxhound's pgo-local.bat)
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
set PATH=%USERPROFILE%\.cargo\bin;%PATH%
cd /d F:\mine\larp-try
for /f "delims=" %%i in ('rustc --print sysroot') do set SYSROOT=%%i
set PROFDATA=%SYSROOT%\lib\rustlib\x86_64-pc-windows-msvc\bin\llvm-profdata.exe
if "%1"=="plain" (
  set RUSTFLAGS=-C target-feature=+crt-static
  cargo build --release -p larp --target-dir F:\mine\larp-try\target-crt 2>&1
)
if "%1"=="instrument" (
  set RUSTFLAGS=-C target-feature=+crt-static -C target-cpu=x86-64-v3 -C profile-generate=F:\mine\larp-try\target\pgo-data --cfg pgo_instrumented
  cargo build --profile dist -p larp --target-dir F:\mine\larp-try\target\pgo-stage1 2>&1
)
if "%1"=="merge" (
  "%PROFDATA%" merge -o F:\mine\larp-try\target\pgo-merged.profdata F:\mine\larp-try\target\pgo-data 2>&1
)
if "%1"=="use" (
  set RUSTFLAGS=-C target-feature=+crt-static -C target-cpu=x86-64-v3 -C profile-use=F:\mine\larp-try\target\pgo-merged.profdata -C llvm-args=-pgo-warn-missing-function
  cargo build --profile dist -p larp --target-dir F:\mine\larp-try\target\pgo-use 2>&1
)
