# 开发题 3 一键启动脚本（Windows PowerShell）
# 用法：右键「使用 PowerShell 运行」，或执行 powershell -ExecutionPolicy Bypass -File .\run.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = ".\.venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Host "[1/3] 创建虚拟环境 .venv ..."
    python -m venv .venv
}

Write-Host "[2/3] 安装依赖 ..."
& $python -m pip install --quiet --upgrade pip
& $python -m pip install --quiet -r requirements.txt

Write-Host "[3/3] 启动服务：http://127.0.0.1:8001/  （账号 admin / 密码 admin123）"
& $python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
