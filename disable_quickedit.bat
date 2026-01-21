@echo off
chcp 65001
powershell -NoProfile -ExecutionPolicy Bypass -Command "$Host.UI.RawUI.WindowTitle = '网络监控'"
powershell -Command "$registryPath = 'HKCU:\Console'; $propertyName = 'QuickEdit'; if (!(Test-Path $registryPath)) { New-Item -Path $registryPath -Force | Out-Null }; Set-ItemProperty -Path $registryPath -Name $propertyName -Value 0"
start /B python cs_net.py