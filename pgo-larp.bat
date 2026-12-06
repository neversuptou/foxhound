@echo off
rem Profile-guided build of larp.exe.  usage: pgo-larp.bat plain | instrument | merge | use
rem plain:      release build with a static CRT (target-crt)
rem instrument: instrumented build; run it with LARP_EXIT_AFTER_S=<seconds> so it writes its profile on a normal exit
rem merge:      merges target\pgo-data into target\pgo-merged.profdata (llvm-profdata of the Rust toolchain)
rem use:        optimized build from that profile (profile "dist": fat LTO, one codegen unit, x86-64-v3)
rem Needs the Visual Studio 2022 Build Tools; set VCVARS if they are not in the default place.
if "%VCVARS%"=="" set "VCVARS=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
call "%VCVARS%" >nul
set PATH=%USERPROFILE%\.cargo\bin;%PATH%
cd /d "%~dp0"
for /f "delims=" %%i in ('rustc --print sysroot') do set SYSROOT=%%i
set PROFDATA=%SYSROOT%\lib\rustlib\x86_64-pc-windows-msvc\bin\llvm-profdata.exe
if "%1"=="plain" (
  set RUSTFLAGS=-C target-feature=+crt-static
  cargo build --release -p larp --target-dir target-crt 2>&1
)
if "%1"=="instrument" (
  set RUSTFLAGS=-C target-feature=+crt-static -C target-cpu=x86-64-v3 -C profile-generate=%~dp0target\pgo-data --cfg pgo_instrumented
  cargo build --profile dist -p larp --target-dir target\pgo-stage1 2>&1
)
if "%1"=="merge" (
  "%PROFDATA%" merge -o target\pgo-merged.profdata target\pgo-data 2>&1
)
if "%1"=="use" (
  set RUSTFLAGS=-C target-feature=+crt-static -C target-cpu=x86-64-v3 -C profile-use=%~dp0target\pgo-merged.profdata -C llvm-args=-pgo-warn-missing-function
  cargo build --profile dist -p larp --target-dir target\pgo-use 2>&1
)
