@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo === 1. Web資産の同期 ===
if exist "index.html" copy /Y index.html www\index.html > nul
call npx cap sync android

echo === 2. Java (Android Studio内蔵) の自動検出 ===
if exist "C:\Program Files\Android\Android Studio\jbr" (
    set "JAVA_HOME=C:\Program Files\Android\Android Studio\jbr"
    set "PATH=%JAVA_HOME%\bin;%PATH%"
)

echo === 3. Android SDK の自動検出 ===
if exist "%LOCALAPPDATA%\Android\Sdk" (
    set "ANDROID_HOME=%LOCALAPPDATA%\Android\Sdk"
)

echo === 4. APKビルド実行 ===
cd android
call gradlew.bat assembleDebug
set BUILD_ERR=%errorlevel%
cd ..

echo.
if %BUILD_ERR% equ 0 (
    echo [成功] app-debug.apk が生成されました！フォルダを開きます...
    explorer /select,"android\app\build\outputs\apk\debug\app-debug.apk"
) else (
    echo [失敗] ビルド中にエラーが発生しました。上の赤い文字またはエラー内容を確認してください。
)
pause
