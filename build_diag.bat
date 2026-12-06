@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
set PATH=%USERPROFILE%\.cargo\bin;%PATH%
set RUSTFLAGS=-C target-feature=+crt-static
set CARGO_TARGET_DIR=F:\mine\larp-try\target-crt-diag
cd /d F:\mine\larp-try
cargo build --release -p larp --features diagnostics 2>&1
