@echo off
chcp 65001 > nul
cd /d "%~dp0"

if not exist "assets\icon-only.png" (
    echo [ERROR] assets\icon-only.png が見つかりません。
    echo assets フォルダを作成し、icon-only.png と splash.png を入れてください。
    pause
    exit
)

echo === 1. @capacitor/assets のインストール ===
call npm install -D @capacitor/assets

echo === 2. Android / iOS アイコン・起動画面の一括自動生成 ===
call npx capacitor-assets generate --iconBackgroundColor "#064e3b" --splashBackgroundColor "#0f172a" --splashBackgroundColorDark "#0f172a"

echo === 3. ネイティブプロジェクトへ同期 ===
call npx cap sync

echo.
echo [完了] 全サイズのアイコンと起動画面が自動生成・反映されました！
echo 続いて 02_update_apk.bat を実行すると、アイコン付きの最新APKが作成されます。
pause
