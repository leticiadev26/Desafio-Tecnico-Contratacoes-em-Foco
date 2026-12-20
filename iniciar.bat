@echo off
cd /d "%~dp0"
echo Iniciando o painel. Mantenha esta janela aberta.
echo Abra no navegador: http://localhost:3000
py src\app.py
echo.
echo O servidor foi encerrado. Pressione qualquer tecla para fechar.
pause >nul
