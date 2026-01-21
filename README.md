# 网络监控工具使用说明

### 环境依赖

```
# 安装环境依赖
pip install pywin32

# 打包命令
.\py环境\Scripts\pyinstaller.exe -F .\xxx.py -i .\icon\xx.ico

# 使用bat文件需要把环境包文件夹改成net，放入根目录
```

## 系统要求

- Windows操作系统
- Python 3.6或更高版本
- 以下Python包：
  - tkinter
  - win32gui
  - win32con
  - winsound

1. 下线监控（丢包监控）
主程序：network_monitor.py（或network_offline_monitor.py）
配置文件：config_offline.ini
IP列表文件：ip_offline.txt
功能：监控IP掉线/丢包，掉线报警，支持动态管理IP，详细日志。
2. 上线监控
主程序：network_online_monitor.py
配置文件：config_online.ini
IP列表文件：ip_online.txt（可自定义）
功能：监控IP上线，只有上线时报警，掉线仅控制台提醒并写日志，支持动态管理IP，详细日志。
主要参数说明
详细列举了所有配置参数及其作用。
使用方法
配置文件和IP列表独立，运行对应程序即可。

## 功能特性

1. 多IP监控
   - 支持同时监控多个IP地址
   - 可通过GUI界面动态添加和移除监控IP
   - IP列表支持从配置文件读取
   - 新增说明标签，帮助用户理解如何管理IP列表

2. 实时监控与告警
   - 持续ping检测IP可达性
   - 连续丢包超过阈值时触发告警
   - 支持声音和消息框双重告警方式
   - 自动关闭的告警消息框，避免打扰
   - 连续丢包次数超限自动停止监控该IP
   - 新增最后监控时间标签，实时显示最新日志时间

3. 日志记录
   - 按日期自动创建日志文件
   - 分IP记录详细监控日志（每次采集均记录）
   - 全局日志仅记录IP状态变化（上线/离线）和重要事件
   - 记录ping响应时间、TTL等详细信息
   - 首次启动时采集所有IP的初始状态并输出到控制台和全局日志

4. 安全保护
   - 连续丢包次数超限自动停止监控
   - 异常中断自动重试机制
   - 优雅的程序退出处理

5. 友好的GUI界面与控制台输出
   - 清晰的IP列表显示，支持显示“IP（名称）”格式，名称可在IP列表文件注释或添加IP时指定
   - 便捷的IP管理操作，添加IP时可填写名称
   - 控制台输出支持彩色高亮：上线为绿色背景，离线为红色背景，便于快速识别
   - 快速访问日志和程序目录
   - 美观的程序图标
   - 新增说明标签和最后监控时间标签，提升用户体验

## 配置说明

配置文件：config_online.ini和config_offline.ini

```ini
[alarm]
# IP地址列表文件路径
ip_file=ip_online.txt
; ip_file=ip_offline.txt

# ping命令超时时间（毫秒）
timeout=1000

# ping间隔时间（秒）
interval=0.8

# 连续丢包报警阈值（次数）
threshold=3

# 报警声音频率（Hz）
frequency=1000

# 报警声音持续时间（毫秒）
duration=1000

# 是否显示丢包提示消息框
show_message_box=false

# 是否启用声音报警
enable_sound=true

# 消息框自动关闭时间（秒）
message_box_timeout=5

# 最大连续丢包次数，超过此次数将自动移除监控
max_consecutive_loss=60

# 最后监控时间更新间隔（秒）
last_monitor_update_interval=30
```

## IP列表文件格式

IP列表文件（默认为ip.txt）的格式说明：
- 每行一个IP地址
- 以#开头的行为注释，将作为该IP的名称（会显示在界面和控制台）
- 空行将被自动跳过

示例：
```text
# 服务器A
192.168.1.1
# 服务器B
192.168.1.2
```

添加IP时也可手动输入名称，支持动态管理。

## 日志文件说明

1. 全局日志
   - 位置：logs/xxx_console_YYYYMMDD.txt
   - 记录：程序启动、停止、IP变更、异常、IP状态变化（上线/离线）、首次采集所有IP状态等重要事件
   - 仅在IP状态发生变化时记录，不会每次采集都写入

2. IP监控日志
   - 位置：logs/xxx_log_xxx_xxx_xxx_xxx_YYYYMMDD.txt
   - 记录：具体IP的每次采集结果（每次采集均写入，包括上线、离线、响应时间等详细信息）

## 运行环境要求

1. Python 3.x
2. 所需Python包（见reqs-python3.12.8.txt）
3. Windows操作系统
4. 确保有访问目标IP的网络权限
5. 防火墙允许ICMP协议

## 使用方法

1. 配置文件设置
   - 根据需要修改config_xxx.ini中的参数
   - 在ip_xxx.txt中添加需要监控的IP
n
2. 启动程序
   - 双击network_offline_monitor.bat（高级版离线监控）、network_online_monitor.bat（高级版上线监控）、monitor_run.bat（简化版）运行程序
   - 或直接运行：python network_offline_monitor.py 、python network_online_monitor.py或 python cs_net.py

3. GUI操作
   - 添加IP：点击"添加IP"按钮，可填写IP和名称（名称可选）
   - 移除IP：选中IP后点击"移除IP"按钮
   - 查看日志：点击"打开日志文件夹"按钮
   - 退出程序：点击窗口关闭按钮，确认后退出
   - 查看说明：查看IP列表下方的说明标签
   - 查看最后监控时间：查看监控状态标签旁的时间标签
   - 控制台输出：上线内容为绿色背景，离线内容为红色背景，其他为默认背景

# IP地址生成器使用说明

1. 功能特点
   - 支持生成指定范围的IP地址列表
   - 可设置IP地址段的起始和结束范围
   - 自动过滤无效IP地址
   - 生成结果可直接用于网络监控工具

2. 使用方法
   - 运行命令：ip_generator.bat 和 python ip_generator.py
   - 按提示输入起始IP和结束IP
   - 生成的IP列表将保存到指定的文本文件中

3. IP范围设置说明
   - 起始IP：输入格式为x.x.x.x（如：192.168.1.1）
   - 结束IP：输入格式为x.x.x.x（如：192.168.1.100）
   - IP范围必须在同一网段内

4. 注意事项
   - 确保输入的IP地址格式正确
   - 起始IP必须小于或等于结束IP
   - 生成的IP列表文件可直接用作监控工具的配置文件
   - 建议生成IP列表前先备份原有的IP配置文件

# IP地址可达性测试工具使用说明

1. 功能特点
   - 支持批量测试IP地址可达性
   - 多线程并发测试，提高效率
   - 实时显示测试进度
   - 分类展示可达和不可达IP
   - 显示ping响应时间
   - 支持测试结果保存

2. 使用方法
   - 运行命令：ip_ping_tester.bat 和 python ip_ping_tester.py
   - 在界面输入起始IP和结束IP
   - 设置并发线程数（默认10，最大500）
   - 点击"开始测试"按钮开始测试
   - 可随时点击"停止测试"中断测试
   - 使用"清除结果"清空当前结果
   - 使用"保存结果"导出测试报告

3. 界面说明
   - IP范围设置：输入要测试的IP地址范围
   - 线程数设置：调整并发测试数量
   - 进度条：显示当前测试进度
   - 可达IP列表：显示可访问的IP及响应时间
   - 不可达IP列表：显示无法访问的IP

4. 注意事项
   - 确保网络环境稳定
   - 合理设置线程数，避免过高导致网络拥堵
   - 大范围IP测试时建议分批进行
   - 部分IP可能因防火墙限制无法ping通
   - 测试结果会受网络状况影响

## 注意事项

1. 程序需要管理员权限才能正常运行
2. 确保防火墙不会阻止ping命令
3. 如果出现程序卡死情况，请观察底部最后监控时间，如长时间未更新说明程序可能已卡死
4. 建议定期检查日志文件，及时处理网络异常情况

## 常见问题

1. Q: 为什么程序无法启动？
   A: 请确保已安装所有必需的Python包，并以管理员权限运行程序。

2. Q: 为什么没有收到警报？
   A: 请检查config.ini中的警报配置，确保show_message_box和enable_sound设置正确。

3. Q: 如何修改监控间隔？
   A: 在config.ini中修改interval参数，单位为秒。

4. Q: 日志文件在哪里？
   A: 日志文件保存在程序目录下的logs文件夹中。

## 更新日志

# 特别说明

1. ip_ping_tester.py win7不能使用