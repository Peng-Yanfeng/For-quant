@echo off
cd /d "%~dp0"

for /f "tokens=*" %%i in ('where python 2^>nul') do ( python -c "print('ok')" >nul 2>&1 && goto :run )
if exist "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe" ( set P=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe && goto :run2 )
if exist "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe" ( set P=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe && goto :run2 )
echo Python not found, please install Python 3.10+
pause & exit /b 1

:run
python -m pip install dash dash-bootstrap-components -q --disable-pip-version-check 2>nul
start "" http://127.0.0.1:8050
python shijuehua_dashboard\app.py
pause
exit /b 0

:run2
"%P%" -m pip install dash dash-bootstrap-components -q --disable-pip-version-check 2>nul
start "" http://127.0.0.1:8050
"%P%" shijuehua_dashboard\app.py
pause
exit /b 0
