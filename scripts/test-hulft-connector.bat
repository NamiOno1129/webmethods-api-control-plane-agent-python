@echo off
chcp 65001 >nul
echo HULFT Gateway Connector - テスト実行
echo ====================================
echo.

REM Python環境確認
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Pythonが見つかりません
    echo Python 3.9以上をインストールしてください
    pause
    exit /b 1
)

REM 仮想環境アクティベート
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo ✅ 仮想環境アクティベート完了
)

REM テストに必要な依存関係インストール
echo テスト依存関係確認中...
pip install pytest pytest-asyncio >nul 2>&1

echo.
echo 🧪 HULFT Gateway Connector テスト開始
echo ------------------------------------

REM 基本テスト実行
python tests\test_hulft_connector.py

if errorlevel 1 (
    echo ❌ テストに失敗しました
    pause
    exit /b 1
)

echo.
echo ✅ すべてのテストが完了しました
echo.

REM 統合テストの案内
echo 📋 統合テストを実行するには:
echo   set TEST_HULFT_GATEWAY_URL=https://your-hulft-gateway.com:8443
echo   set TEST_HULFT_USERNAME=admin
echo   set TEST_HULFT_PASSWORD=your-password
echo   python tests\test_hulft_connector.py
echo.

pause
