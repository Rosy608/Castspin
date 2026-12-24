@echo off
REM ============================================================
REM  Exp2 - open MATLAB already cd'd into this package folder
REM
REM  This file uses %~dp0 (the folder this .bat lives in), so the
REM  whole folder can be copied to any machine / any path without
REM  editing anything here.
REM
REM  After MATLAB starts, type in its Command Window (prompt >>):
REM
REM      run_exp2('T01', 'smoke', true)      % self-test, auto-responds
REM      run_exp2('000', 'practice', 15)     % practice only, real keys
REM      run_exp2('001')                     % full run (~43 min)
REM      run_detect_only('001')             % both detection tasks (redo, ~8 min)
REM      run_detect_dyn_only('001')         % dynamic detection only (redo, ~4 min)
REM      addpath('tools'); shx_test_balance  % verify orientation/light balancing
REM
REM  Version: Exp2-1104
REM  Full run = 15 practice + 432 formal + 80 static-detect + 80 dynamic-detect
REM  NOTE: orientations are deterministically counterbalanced against conditions
REM        (36 lattice points x 36 trials per cell), so no post-hoc correction
REM        for orientation is needed. Do not change nBlocks/trialsPerBlock/
REM        startFrameList independently -- experiment_config hard-errors if the
REM        balance invariant nBlocks*(trialsPerBlock/nCell)==numel(startFrameList)
REM        is violated.
REM ============================================================
setlocal

set "PKG_DIR=%~dp0"
if "%PKG_DIR:~-1%"=="\" set "PKG_DIR=%PKG_DIR:~0,-1%"

set "MATLAB_EXE=C:\Program Files\MATLAB\R2023b\bin\matlab.exe"
if not exist "%MATLAB_EXE%" set "MATLAB_EXE=C:\Program Files\MATLAB\R2022b\bin\matlab.exe"
if not exist "%MATLAB_EXE%" set "MATLAB_EXE=C:\Program Files\MATLAB\R2021b\bin\matlab.exe"
if not exist "%MATLAB_EXE%" set "MATLAB_EXE=C:\Program Files\MATLAB\R2020b\bin\matlab.exe"
if not exist "%MATLAB_EXE%" set "MATLAB_EXE="

if not defined MATLAB_EXE (
  for %%M in (matlab.exe) do if not "%%~$PATH:M"=="" set "MATLAB_EXE=%%~$PATH:M"
)
if not defined MATLAB_EXE (
  echo [ERROR] matlab.exe not found.
  echo         Open this .bat in Notepad and set MATLAB_EXE to your path.
  pause
  exit /b 1
)

echo Package dir: %PKG_DIR%
echo MATLAB exe : %MATLAB_EXE%
echo.
echo In the MATLAB Command Window type:
echo     run_exp2('T01', 'smoke', true)      self-test, auto-responds, ~3 min
echo     run_exp2('000', 'practice', 15)     practice only, real keys
echo     run_exp2('001')                     full run, ~43 min
echo     run_detect_only('001')             both detection tasks (redo, ~8 min)
echo     run_detect_dyn_only('001')         dynamic detection only (redo, ~4 min)
echo.
echo NOTE: call the function directly. Do NOT use run('run_exp2.m') -
echo       run() reads files as GBK and will garble the Chinese text.
echo.

start "" "%MATLAB_EXE%" -sd "%PKG_DIR%"

endlocal
