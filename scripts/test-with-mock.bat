@echo off
chcp 65001 >nul
echo HULFT Agent - Mock Server テスト
echo ================================
echo.

REM モックサーバーが起動しているか確認
echo 🔍 Mock Server 接続確認中...
curl -s http://localhost:8443/api/v1/health >nul 2>&1
if errorlevel 1 (
    echo ❌ Mock Server が起動していません
    echo scripts\start-hulft-mock.bat を実行してください
    pause
    exit /b 1
)

echo ✅ Mock Server 接続確認完了

REM テスト用環境変数設定
set HULFT_GATEWAY_URL=http://localhost:8443
set HULFT_ADMIN_USERNAME=admin
set HULFT_ADMIN_PASSWORD=admin123
set RUNTIME_NAME=HULFT-Mock-Test
set CONTROL_PLANE_URL=http://localhost:8080
set CONTROL_PLANE_USERNAME=Administrator
set CONTROL_PLANE_PASSWORD=manage
set LOG_LEVEL=DEBUG
set VERIFY_SSL=false

echo.
echo 📋 テスト設定:
echo   Mock Server: %HULFT_GATEWAY_URL%
echo   Admin User: %HULFT_ADMIN_USERNAME%
echo   Runtime Name: %RUNTIME_NAME%
echo.

echo 🧪 HULFT Connector テスト実行中...
python tests\test_hulft_connector.py

echo.
echo 🚀 Agent 動作テスト実行中...
python examples\hulft_gateway_example.py

pause
