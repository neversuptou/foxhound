@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
set PATH=%USERPROFILE%\.cargo\bin;%PATH%
set RUSTFLAGS=-C target-cpu=x86-64-v3
cd /d F:\mine\foxhound
cargo build --profile dist -p victory --target-dir F:\mine\foxhound\target\dist 2>&1
