@echo off
cd /d C:\Users\Rafi\Desktop\ENVEDA-CASMI
"C:\Users\Rafi\Desktop\Git\bin\bash.exe" --noprofile --norc scripts/daily_submit.sh >> reports\daily_submit.log 2>&1
echo %date% %time% run-ok rc=%errorlevel% >> reports\daily_submit.log
