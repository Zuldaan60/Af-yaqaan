@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt -r requirements-build.txt || exit /b 1
python prepare_model.py || exit /b 1
python selftest.py || exit /b 1

REM Isku gee bogagga iyo tusmada qaamuuska Rummani galka uu app-ku filayo.
if not exist "rummani" mkdir "rummani"
if not exist "index.json" (echo Khalad: index.json lama helin & exit /b 1)
if not exist "fusul.json" (echo Khalad: fusul.json lama helin & exit /b 1)
copy /Y "index.json" "rummani\index.json" >nul || exit /b 1
copy /Y "fusul.json" "rummani\fusul.json" >nul || exit /b 1
for %%F in (??.jpg) do copy /Y "%%F" "rummani\%%F" >nul || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --name Afyaqaan --icon icon.ico --add-data "icon.ico;." --collect-all ctranslate2 --collect-all sentencepiece --collect-all sherpa_onnx --collect-all lameenc --add-data "voices;voices" --collect-all docx --collect-all reportlab --collect-all arabic_reshaper --collect-all bidi --add-data "model;model" --add-data "glossary.csv;." --add-data "saxitaan.csv;." --add-data "qaamuus_ar.csv;." --add-data "arabic.db;." --add-data "muraadif.json;." --add-data "muraadif_weyn.json;." --add-data "rummani;rummani" --add-data "qaamuus.json;." --add-data "qaamuus_so.pdf;." --add-data "english.db;." --add-data "wiktionary.db;." --add-data "muraadif_hubsan.csv;." app.py || exit /b 1
start /wait "" dist\Afyaqaan\Afyaqaan.exe --hubi || (type hubin-khalad.txt & exit /b 1)
where iscc >nul 2>nul && (set "ISCC=iscc") || (set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe")
"%ISCC%" installer.iss || exit /b 1
echo Diyaar: Output\Afyaqaan-Setup.exe
