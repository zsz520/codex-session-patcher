# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onefile spec（纯新增文件，不改上游 codex-patcher.spec）。

构建（仓库根目录执行）：
  python -m PyInstaller packaging/onefile.spec --clean --noconfirm
产物：
  dist/codex-patcher.exe

与上游 codex-patcher.spec 的差异：
  * onefile：EXE 直接吃 binaries/datas，不再 COLLECT 成目录
  * 不排除 web 后端，把 FastAPI/uvicorn + 前端 dist 一起打包
  * 入口换成 packaging/launcher.py（上游 cli.py 相对导入无法直接当脚本跑）
  * 前端资源按 web/frontend/dist/... 结构写入 _MEIPASS
"""

import os

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

ROOT = os.path.dirname(os.path.abspath(SPECPATH))
FRONTEND_DIST = os.path.join(ROOT, "web", "frontend", "dist")

if not os.path.isdir(FRONTEND_DIST):
    raise SystemExit(
        "缺少前端构建产物 web/frontend/dist；"
        "请先执行 cd web/frontend && npm ci && npm run build"
    )

datas = collect_data_files("codex_session_patcher")

for dirpath, _dirnames, filenames in os.walk(FRONTEND_DIST):
    rel = os.path.relpath(dirpath, ROOT).replace("\\", "/")
    for name in filenames:
        datas.append((os.path.join(dirpath, name), rel))

hiddenimports = []
hiddenimports += collect_submodules("codex_session_patcher")
hiddenimports += collect_submodules("web")
hiddenimports += collect_submodules("uvicorn")
hiddenimports += [
    "fastapi",
    "starlette",
    "starlette.routing",
    "starlette.staticfiles",
    "anyio",
    "anyio._backends._asyncio",
    "pydantic",
    "pydantic_core",
    "websockets",
    "websockets.legacy",
    "websockets.legacy.server",
    "httpx",
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.http.httptools_impl",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.websockets_impl",
    "uvicorn.protocols.websockets.wsproto_impl",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "sqlite3",
    "json",
]

a = Analysis(
    [os.path.join(SPECPATH, "launcher.py")],
    pathex=[ROOT],
    binaries=collect_dynamic_libs("pydantic_core"),
    datas=datas,
    hiddenimports=sorted(set(hiddenimports)),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "_pytest",
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
        "IPython",
        "notebook",
        "tkinter",
        "PyQt5",
        "PySide6",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="codex-patcher",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
