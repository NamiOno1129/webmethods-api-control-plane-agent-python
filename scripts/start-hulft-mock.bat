@echo off
chcp 65001 >nul
echo HULFT API Gateway Mock Server
echo ============================
echo.

REM Python環境確認
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Pythonが見つかりません
    echo Python 3.9以上をインストールしてください
    pause
    exit /b 1
)

REM 必要な依存関係インストール
echo 📦 必要な依存関係をインストール中...
pip install aiohttp aiohttp-cors >nul 2>&1

echo.
echo 🚀 HULFT Mock Server を起動中...
echo ポート: 8443
echo ダッシュボード: http://localhost:8443/api/v1/dashboard/summary
echo ヘルスチェック: http://localhost:8443/api/v1/health
echo.
echo 認証情報:
echo   admin / admin123
echo   testuser / password123
echo   hulftadmin / hulft2024
echo.

REM 先ほど作成したモックサーバーファイルを配置してから実行
if exist "mock\hulft_gateway_mock.py" (
    python mock\hulft_gateway_mock.py --port 8443 --log-level INFO
) else (
    echo ❌ mock\hulft_gateway_mock.py が見つかりません
    echo モックサーバーファイルを配置してください
    pause
    exit /b 1
)

echo.
echo 👋 Mock Server が停止されました
pause
