# Mijia API Server

米家 API Server，底层使用 [`mijiaAPI`](https://pypi.org/project/mijiaAPI/)。

## 功能

- `GET /login`
  - 已登录时返回 `logged_in: true`
  - 未登录时启动二维码登录流程，并返回二维码地址
- `GET /devices`
  - 返回当前账号下的设备列表，包含自有设备和共享设备
- `GET /device-models/{device_model}/info`
  - 查询设备型号支持的属性和动作定义，例如 `yeelink.light.lamp4`
- `GET /devices/{did}/properties/{prop_name}`
  - 读取指定设备属性，例如 `on`
- `POST /devices/properties/batch`
  - 使用 `did/siid/piid` 批量读取多个 MIoT 属性，按请求顺序返回结果
- `PUT /devices/{did}/properties/{prop_name}`
  - 写入指定设备属性，例如将 `on` 设置为 `true`
- `POST /devices/{did}/actions/run`
  - 使用 `did/siid/aiid` 执行设备动作，支持可选输入参数 `in_params`
- Swagger / OpenAPI
  - Swagger UI: `/docs`
  - OpenAPI JSON: `/openapi.json`

## 运行

### 1. 安装依赖

```bash
uv sync --index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

或：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -e .
```

### 2. 启动服务

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

或直接运行入口脚本：

```bash
uv run python run_server.py
```

### 3. 登录

首次调用：

```bash
curl http://127.0.0.1:8000/login
```

如果尚未登录，会返回类似：

```json
{
  "logged_in": false,
  "qr_url": "https://account.xiaomi.com/longPolling/downloadQrImg?...",
  "detail": "scan_qr"
}
```

直接打开返回的 `qr_url`，使用米家 APP 扫码即可。

### 4. 设置属性

```bash
curl -X PUT http://127.0.0.1:8000/devices/<did>/properties/on \
  -H 'Content-Type: application/json' \
  -d '{"value": true}'
```

### 5. 查看设备型号支持的属性和动作

```bash
curl http://127.0.0.1:8000/device-models/yeelink.light.lamp4/info
```

返回内容为 `mijiaAPI.get_device_info()` 的原始结果，其中包含该型号支持的属性和动作定义。

### 6. 批量查询属性

```bash
curl -X POST http://127.0.0.1:8000/devices/properties/batch \
  -H 'Content-Type: application/json' \
  -d '{
    "items": [
      {"did": "123456789", "siid": 2, "piid": 1},
      {"did": "123456789", "siid": 2, "piid": 2},
      {"did": "987654321", "siid": 3, "piid": 1}
    ]
  }'
```

返回示例：

```json
{
  "items": [
    {"did": "123456789", "siid": 2, "piid": 1, "code": 0, "value": true},
    {"did": "123456789", "siid": 2, "piid": 2, "code": 0, "value": 75},
    {"did": "987654321", "siid": 3, "piid": 1, "code": 0, "value": 26}
  ]
}
```

### 7. 执行动作

```bash
curl -X POST http://127.0.0.1:8000/devices/123456789/actions/run \
  -H 'Content-Type: application/json' \
  -d '{
    "siid": 2,
    "aiid": 1,
    "in_params": []
  }'
```

返回示例：

```json
{
  "did": "123456789",
  "siid": 2,
  "aiid": 1,
  "code": 0,
  "out": [],
  "success": true
}
```

该接口会直接调用底层 `mijiaAPI.run_action()`，适合按 MIoT 的 `siid/aiid` 原始方式执行动作。

## 配置

可通过环境变量覆盖默认配置：

- `MIJIA_SERVER_DATA_DIR`：认证数据目录，默认 `.mijia-api-data`
- `MIJIA_SERVER_DOCS_URL`：Swagger 路径，默认 `/docs`
- `MIJIA_SERVER_OPENAPI_URL`：OpenAPI 路径，默认 `/openapi.json`
- `MIJIA_SERVER_HOST`：服务监听地址，默认 `0.0.0.0`
- `MIJIA_SERVER_PORT`：服务端口，默认 `8000`

## Windows 打包为 EXE

建议在 Windows 本机上打包，不要在 Linux 下交叉打包 Windows `.exe`。

### 1. 准备环境

- 安装 Python 3.12
- 进入项目目录
- 创建虚拟环境并安装依赖
- 确保后续执行打包命令时，使用的是这个虚拟环境里的 Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -e .
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple pyinstaller
```

### 2. 构建 exe

在项目根目录执行：

```powershell
.\.venv-win\Scripts\Activate.ps1
python -m PyInstaller --clean mijia-api-server.spec
```

构建完成后，可执行文件位于：

```powershell
dist\mijia-api-server.exe
```

如果之前打过包，建议先删除旧产物再重新构建：

```powershell
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
python -m PyInstaller --clean mijia-api-server.spec
```

### 3. 运行 exe

```powershell
$env:MIJIA_SERVER_HOST="0.0.0.0"
$env:MIJIA_SERVER_PORT="8000"
.\dist\mijia-api-server.exe
```

如果需要自定义认证数据目录，也可以在运行前设置：

```powershell
$env:MIJIA_SERVER_DATA_DIR=".mijia-api-data"
.\dist\mijia-api-server.exe
```

启动后访问：

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI: `http://127.0.0.1:8000/openapi.json`

### 4. 常见问题

如果运行时提示 `ModuleNotFoundError: No module named 'uvicorn'`，通常是以下原因之一：

- 打包时没有激活项目虚拟环境
- 使用了系统里的 `pyinstaller`，而不是 `.venv` 对应的解释器
- 运行的是旧的 `dist\mijia-api-server.exe`

建议按下面顺序重新执行：

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip show uvicorn
python -m PyInstaller --clean mijia-api-server.spec
```

如果希望一直使用清华源，也可以先执行：

```powershell
python -m pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

如果你是从 `\\wsl.localhost\...` 路径直接运行 `.exe`，建议先复制到 Windows 本地目录再运行，例如：

```powershell
C:\tools\mijia-api-server\dist\mijia-api-server.exe
```

这样可以避免后续认证文件读写和权限路径问题。

## 说明

- 认证文件默认保存在 `.mijia-api-data/auth.json`
- `/login` 在未登录时优先返回小米官方二维码图片 URL
- `/assets/qr.png` 保留为兼容路由，用于读取本地二维码文件（如果底层库或后续流程生成了文件）
- 如果依赖未安装，接口会返回可读错误信息
