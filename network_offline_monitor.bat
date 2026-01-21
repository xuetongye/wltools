:: 使用python环境调用py文件执行，输出日志
@echo off
chcp 65001
powershell -Command "$Host.UI.RawUI.WindowTitle = '网络监控'"
powershell -Command "$registryPath = 'HKCU:\Console'; $propertyName = 'QuickEdit'; if (!(Test-Path $registryPath)) { New-Item -Path $registryPath -Force | Out-Null }; Set-ItemProperty -Path $registryPath -Name $propertyName -Value 0"
start cmd /k "title 网络监控 && .\net\python.exe .\network_offline_monitor.py"