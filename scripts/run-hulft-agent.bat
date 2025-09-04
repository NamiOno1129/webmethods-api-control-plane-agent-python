@echo off
chcp 65001 >nul
echo HULFT API Gateway - webMethods Control Plane Agent
echo ==================================================
echo.

REM 設定ファイル確認
if not exist "config\hulft_gateway.env" (
    echo ❌ 設定ファイルが見つかりません
    echo config\hulft_gateway.env.example をコピーして設定を行ってください
    echo.
    echo コピー例:
    echo copy config\hulft_gateway.env.example config\hulft_gateway.env
    pause
    exit /b 1
)

REM 環境変数読み込み
echo 設定ファイル読み込み中...
for /f "usebackq tokens=1,2 delims==" %%a in ("config\hulft_gateway.env") do (
    if not "%%a"=="" if not "%%a:~0,1%%"=="#" (
        set "%%a=%%b"
    )
)

echo ✅ 設定読み込み完了
echo.

REM Python仮想環境確認
if exist "venv\Scripts\activate.bat" (
    echo Python仮想環境をアクティベート中...
    call venv\Scripts\activate.bat
    echo ✅ 仮想環境アクティベート完了
) else (
    echo ⚠️  仮想環境が見つかりません
    echo install-python-deps.bat を実行してください
)

echo.
echo HULFT Gateway Agent 起動中...
echo ----------------------------------------
echo Gateway URL: %HULFT_GATEWAY_URL%
echo Runtime Name: %RUNTIME_NAME%
echo Control Plane: %CONTROL_PLANE_URL%
echo Health Check Port: %HEALTH_CHECK_PORT%
echo ----------------------------------------
echo.

REM Agent実行
python examples\hulft_gateway_example.py

if errorlevel 1 (
    echo.
    echo ❌ Agent実行中にエラーが発生しました
    echo ログを確認してください
    pause
    exit /b 1
)

echo.
echo 👋 Agent が正常に終了しました
pause
