@echo off
:: Muda para a pasta onde este arquivo está localizado
cd /d "%~dp0"

title PinBot Cozinha Inteligente
echo.
echo  ==========================================
echo   PinBot Cozinha Inteligente - Instalando
echo  ==========================================
echo.

:: Tenta encontrar o Python em diferentes locais
set PYTHON_CMD=

:: 1. Tenta pelo PATH normal
python --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=python
    goto :encontrado
)

:: 2. Tenta py launcher (instalador oficial python.org)
py --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=py
    goto :encontrado
)

:: 3. Busca nas pastas mais comuns do Windows
for %%V in (3.14 3.13 3.12 3.11 3.10) do (
    if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" (
        set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
        goto :encontrado
    )
)

:: 4. Busca instalacao da Microsoft Store
for %%V in (314 313 312 311 310) do (
    if exist "%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe" (
        set "PYTHON_CMD=%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe"
        goto :encontrado
    )
)

:: Nenhum encontrado
echo.
echo [ERRO] Python nao encontrado automaticamente.
echo.
echo Solucao rapida: Abra o CMD e execute:
echo   pip install -r requirements.txt
echo   python app.py
echo.
echo Ou adicione o Python ao PATH:
echo   Procure "Variaveis de Ambiente" no Windows
echo   Adicione a pasta do Python em "Path"
echo.
pause
exit /b

:encontrado
echo Python encontrado: %PYTHON_CMD%
echo.

:: Instala dependencias
echo [1/2] Instalando dependencias...
"%PYTHON_CMD%" -m pip install -r requirements.txt --quiet

echo.
echo [2/2] Iniciando o app...
echo.
"%PYTHON_CMD%" app.py

pause
