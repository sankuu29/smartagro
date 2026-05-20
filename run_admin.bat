@echo off
cd /d C:\agroguide\backend

echo Starting AgroGuide (Admin Panel)...
start http://127.0.0.1:5000/admin_login

python app.py
pause