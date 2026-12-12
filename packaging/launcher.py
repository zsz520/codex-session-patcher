# -*- coding: utf-8 -*-
"""单文件 EXE 启动器（不改动上游任何源码）。

职责：
1. 无参数（Windows 双击）时启动 Web UI 并自动打开浏览器，而不是像原 CLI 那样
   处理完最新会话就退出、导致控制台窗口一闪而过。
2. 端口被占用时自动顺延，并把浏览器指向实际端口。
3. Windows 控制台切 UTF-8，避免 emoji / 中文变问号。
4. 出错时留住窗口（仅交互终端）。
5. 其余参数原样交给上游 CLI（codex_session_patcher.cli:main）。

设计约束：本文件与 packaging/ 目录是纯新增文件，不修改上游任何被跟踪文件，
因此 GitHub Actions 里 `git merge upstream/main` 永远不会产生冲突。
"""

from __future__ import annotations

import os
import socket
import sys
import traceback


# ── 控制台编码 ──────────────────────────────────────────────────────────────
def _init_windows_console() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
    except Exception:
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


FROZEN = getattr(sys, "frozen", False)


# ── 资源定位 ────────────────────────────────────────────────────────────────
def _dist_dir() -> str | None:
    """定位前端构建产物：onefile 解包目录 / 源码目录。"""
    candidates = [
        os.path.join(getattr(sys, "_MEIPASS", ""), "web", "frontend", "dist"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "frontend", "dist"),
        os.path.join(os.getcwd(), "web", "frontend", "dist"),
    ]
    for path in candidates:
        if path and os.path.isdir(path):
            return os.path.abspath(path)
    return None


def _ensure_static_mount(app) -> str | None:
    """确保前端静态目录已挂载（上游在 import 时按 __file__ 判断，frozen 下未必命中）。"""
    from fastapi.staticfiles import StaticFiles

    for route in app.routes:
        if getattr(route, "name", None) == "static":
            return "already-mounted"

    dist = _dist_dir()
    if not dist:
        return None
    app.mount("/", StaticFiles(directory=dist, html=True), name="static")
    return dist


def _pick_free_port(host: str, port: int, tries: int = 20) -> int:
    for candidate in range(port, port + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, candidate))
                return candidate
            except OSError:
                continue
    return port


# ── Web UI 启动 ─────────────────────────────────────────────────────────────
def _extract_opt(argv: list[str], name: str, default: str) -> str:
    if name in argv:
        idx = argv.index(name)
        if idx + 1 < len(argv):
            return argv[idx + 1]
    for item in argv:
        if item.startswith(name + "="):
            return item.split("=", 1)[1]
    return default


def run_web(argv: list[str]) -> int:
    import threading
    import webbrowser

    import uvicorn

    from web.backend.main import app

    host = _extract_opt(argv, "--host", "127.0.0.1")
    port = int(_extract_opt(argv, "--port", "8080"))
    port = _pick_free_port(host, port)
    url = f"http://{host}:{port}"

    dist = _ensure_static_mount(app)
    if dist and dist != "already-mounted":
        print(f"[launcher] 前端目录: {dist}")

    print(f"📍 访问地址: {url}")
    print("   关闭本窗口即停止服务（Ctrl+C 同理）")

    if not os.environ.get("CSP_NO_BROWSER"):
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    uvicorn.run(app, host=host, port=port, log_level="info")
    return 0


# ── 入口 ────────────────────────────────────────────────────────────────────
def _pause_if_needed() -> None:
    if not FROZEN:
        return
    try:
        if not sys.stdin or not sys.stdin.isatty():
            return
        input("\n按回车键退出...")
    except Exception:
        pass


def main() -> int:
    if FROZEN:
        _init_windows_console()

    argv = sys.argv[1:]
    # 双击（无参数）或显式 --web → 走 Web UI
    if not argv or "--web" in argv or any(a.startswith("--web") for a in argv):
        return run_web(argv)

    from codex_session_patcher.cli import main as cli_main

    result = cli_main()
    return result if isinstance(result, int) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        _pause_if_needed()
        sys.exit(1)
