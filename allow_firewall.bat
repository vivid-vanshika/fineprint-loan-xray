@echo off
:: Only needed if your phone can't connect. Opens port 8000 for FinePrint (asks for admin).
powershell -NoProfile -Command "Start-Process cmd -Verb RunAs -ArgumentList '/c netsh advfirewall firewall add rule name=\"FinePrint backend 8000\" dir=in action=allow protocol=TCP localport=8000 profile=any & pause'"
