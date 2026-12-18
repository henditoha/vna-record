@echo off
echo =========================================
echo Building Eka Record App Executable...
echo =========================================

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Ensure PyInstaller is installed
pip install pyinstaller

REM Clean previous builds
if exist "build" rmdir /s /q "build"
if exist "dist\EkaRecord" rmdir /s /q "dist\EkaRecord"

REM Build using PyInstaller
REM --noconsole hides the command prompt window when the app runs
REM --onedir creates a folder with the executable and all dependencies
REM --add-data copies config.json to the output folder
REM --icon sets the icon for the .exe (pastikan ada file icon.ico)
pyinstaller --noconfirm --onedir --windowed --name "EkaRecord" --icon="assets\icon.ico" --add-data "config.json;." --add-data "assets;assets" main.py

echo.
echo Build complete! The executable is located in the dist\EkaRecord folder.
echo You can now use Inno Setup to compile the installer_script.iss.
pause
