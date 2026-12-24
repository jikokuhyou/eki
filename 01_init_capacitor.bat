@echo off
chcp 65001 > nul
cd /d "%~dp0"

if not exist "index.html" (
    echo [ERROR] mahjong.html を index.html にリネームして同じフォルダに置いてください。
    pause
    exit
)

echo === 1. Capacitor 初期化 ===
call npm init -y
call npm install @capacitor/core @capacitor/cli @capacitor/android @capacitor/ios
call npx cap init "麻雀チェッカー" "com.masakiyo.mahjong" --web-dir="www"

echo === 2. Web資産コピー ===
if not exist "www" mkdir www
copy /Y index.html www\index.html > nul
if exist "icon-192.png" copy /Y icon-192.png www\icon-192.png > nul
if exist "icon-512.png" copy /Y icon-512.png www\icon-512.png > nul

echo === 3. Android / iOS プロジェクト生成 ===
call npx cap add android
call npx cap add ios
call npx cap sync

echo === 4. Android カメラ権限の自動追加 ===
powershell -NoProfile -Command "$p='android\app\src\main\AndroidManifest.xml'; $c=Get-Content $p -Raw; if($c -notmatch 'android.permission.CAMERA'){ $c=$c -replace '(<manifest[^>]*>)', \"`$1`r`n    <uses-permission android:name=`\"android.permission.CAMERA`\" />\"; Set-Content $p $c -Encoding UTF8 }"

echo === 5. Android APK ビルド開始 ===
cd android
call gradlew.bat assembleDebug
cd ..

echo.
echo [完了] android\app\build\outputs\apk\debug\app-debug.apk が生成されました！
pause
