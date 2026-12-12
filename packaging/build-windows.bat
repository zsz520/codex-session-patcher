@echo off
REM ============================================================
REM  本地构建单文件 EXE（与 GitHub Actions 完全一致的步骤）
REM  产物: dist\codex-patcher.exe
REM ============================================================
setlocal enabledelayedexpansion
cd /d "%~dp0.."
echo === 仓库目录: %CD% ===

set PY=
where python >nul 2>nul && python -c "import sys;raise SystemExit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set PY=python
if not defined PY (where py >nul 2>nul && py -3 -c "import sys;raise SystemExit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set PY=py -3)
if not defined PY (
  echo ERROR: 需要 Python 3.11+ ^(建议 3.13^)
  exit /b 1
)
echo 使用 Python: %PY%

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] 创建虚拟环境...
  %PY% -m venv .venv || exit /b 1
) else (
  echo [1/4] 复用已有 .venv
)
set VPY=.venv\Scripts\python.exe

echo [2/4] 安装依赖...
%VPY% -m pip install -q --upgrade pip
%VPY% -m pip install -q "fastapi>=0.100" "uvicorn>=0.23" "pydantic>=2" "websockets>=11" "httpx>=0.24" "pyinstaller>=6.0" || exit /b 1

echo [3/4] 构建前端...
if not exist "web\frontend\dist\index.html" (
  pushd web\frontend
  call npm ci --no-audit --no-fund
  if errorlevel 1 (popd & exit /b 1)
  call npm run build
  if errorlevel 1 (popd & exit /b 1)
  popd
) else (
  echo 已存在 web\frontend\dist，跳过（删除该目录可强制重建）
)

echo [4/4] PyInstaller 打包...
%VPY% -m PyInstaller packaging\onefile.spec --clean --noconfirm || exit /b 1

echo.
if exist "dist\codex-patcher.exe" (
  for %%F in ("dist\codex-patcher.exe") do echo 构建成功: %%~fF  ^(%%~zF 字节^)
  echo 双击启动 Web UI；带参数启动 CLI
) else (
  echo 构建失败，请检查上方日志
  exit /b 1
)
endlocal
