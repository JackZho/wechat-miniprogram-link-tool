@echo off
echo ========================================
echo 微信小程序跳转工具 - 打包脚本
echo ========================================
echo.

REM 检查 Python 版本
python --version
if errorlevel 1 (
    echo 错误: 未找到 Python，请确保已安装 Python 3.10+
    pause
    exit /b 1
)

echo.
echo [1/3] 安装依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo 错误: 安装依赖失败
    pause
    exit /b 1
)

echo.
echo [2/3] 开始打包...
pyinstaller --noconfirm --onefile --windowed ^
    --name "微信小程序跳转工具" ^
    --add-data "config.py;." ^
    --hidden-import "PyQt5.sip" ^
    main.py

if errorlevel 1 (
    echo 错误: 打包失败
    pause
    exit /b 1
)

echo.
echo [3/3] 打包完成！
echo 可执行文件位置: dist\微信小程序跳转工具.exe
echo.
pause
