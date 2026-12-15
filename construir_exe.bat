@echo off
cd /d "%~dp0"
py -m pip install pygame-ce pyinstaller || goto error
py -m PyInstaller --onefile --noconsole --name LUMA8 luma8.py || goto error
py -m PyInstaller --onefile --noconsole --name LUDEV ludev.py || goto error
py -m PyInstaller --onefile --noconsole --name ACTUALIZAR actualizar.py || goto error
if not exist dist\roms mkdir dist\roms
copy /y eco.luma dist\roms\eco.luma || goto error
echo.
echo Listo: en dist estan LUMA8.exe, LUDEV.exe y ACTUALIZAR.exe
pause
exit /b
:error
echo.
echo Algo fallo. Copia el mensaje de arriba y pasamelo.
pause
