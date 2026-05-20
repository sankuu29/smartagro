@echo off
cd /d C:\agroguide\backend

echo Starting AgroGuide (User Panel)...
start http://127.0.0.1:5000/landing

python app.py
pause