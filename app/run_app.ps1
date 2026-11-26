# 启动番茄智能管家（首次自动创建虚拟环境并装依赖）
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venv = Join-Path $root ".venv"
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = "D:\python\python.exe" }
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    Write-Host "首次运行：创建虚拟环境并安装依赖（约 2—5 分钟）..."
    & $py -m venv $venv
    & (Join-Path $venv "Scripts\python.exe") -m pip install --disable-pip-version-check -q `
        -i https://pypi.tuna.tsinghua.edu.cn/simple -r (Join-Path $root "requirements.txt")
}
$env:PYTHONIOENCODING = "utf-8"
& (Join-Path $venv "Scripts\python.exe") -m streamlit run (Join-Path $root "app.py") --server.port 8501
