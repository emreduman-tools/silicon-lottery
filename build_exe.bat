@echo off
rem SiliconLottery.exe uretir (Windows'ta bir kez calistirin). Python kurulu olmali.
rem upload_url.txt (ilk satir: https://... adres) bu klasorde varsa exe'nin icine gomulur.
rem silikon.ico bu klasorde varsa exe simgesi ve pencere simgesi olarak kullanilir.
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller customtkinter pillow
if errorlevel 1 goto hata
set EKSTRA=
if exist upload_url.txt set EKSTRA=--add-data "upload_url.txt;."
set IKON=
if exist silikon.ico set IKON=--icon silikon.ico --add-data "silikon.ico;."
python -m PyInstaller --onefile --windowed --uac-admin --name SiliconLottery --collect-all customtkinter --hidden-import silikon_gui %IKON% %EKSTRA% silikon_piyango.py
if errorlevel 1 goto hata
echo.
echo Tamam: dist\SiliconLottery.exe
echo.
echo SHA-256 (README/indirme sayfasinda paylasin ki kullanicilar dosyayi dogrulayabilsin):
certutil -hashfile dist\SiliconLottery.exe SHA256
goto son
:hata
echo.
echo HATA: exe uretilemedi.
:son
pause
