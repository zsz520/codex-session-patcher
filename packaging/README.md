# packaging — 单文件 EXE 打包层

上游仓库只提供 one-folder 的 CLI 打包（`codex-patcher.spec`，且排除 `web.backend`）。
本目录是**纯新增**的打包层，不修改上游任何被跟踪文件，因此
`git merge upstream/main` 永远不产生冲突。

## 文件

| 文件 | 作用 |
| --- | --- |
| `launcher.py` | EXE 入口。无参数（双击）或 `--web` → 启动 Web UI（端口占用自动顺延、自动开浏览器、Windows 控制台 UTF-8）；其余参数原样透传上游 CLI |
| `onefile.spec` | PyInstaller onefile 配置。打包 FastAPI/uvicorn + `web/frontend/dist` 前端产物，产物为单个 exe |
| `build-windows.bat` | 本地一键构建（与 CI 步骤一致） |

## 本地构建

```bat
packaging\build-windows.bat
```

或手动：

```bash
cd web/frontend && npm ci && npm run build && cd ../..
python -m pip install fastapi uvicorn pydantic websockets httpx "pyinstaller>=6.0"
python -m PyInstaller packaging/onefile.spec --clean --noconfirm
# 产物: dist/codex-patcher.exe
```

## 自动构建（GitHub Actions）

`.github/workflows/build-exe.yml`：

1. `sync` 任务：`git fetch upstream && git merge upstream/main`，有新提交就推回本仓库
2. `build` 任务（windows-latest）：安装 Python 3.13 + Node 22 → 构建前端 → PyInstaller → 上传 Artifact → 发布 Release（tag = `v<版本号>`，同名则覆盖资产）

触发：每天 UTC 19:00（北京时间 03:00）定时、手动 `workflow_dispatch`、以及 `packaging/**` 或 workflow 自身变更时。

## 双击行为

| 场景 | 行为 |
| --- | --- |
| 双击 exe（无参数） | 启动 Web UI，`http://127.0.0.1:8080`，自动开浏览器；8080 占用则顺延到 8081… |
| `codex-patcher.exe --latest --dry-run` | 走上游 CLI，行为与命令行版完全一致 |
| 设 `CSP_NO_BROWSER=1` | 启动 Web UI 但不自动开浏览器 |

## 已知限制

- onefile 每次启动会解包到 `%TEMP%\_MEIxxxx`，冷启动约 1.5s，体积约 20MB
- 未做代码签名，Windows Defender / 360 可能误报
- `console=True`：双击后保留一个控制台窗口作为服务进程，关闭窗口即停止服务
