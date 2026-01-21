#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Time    : 2025/5/14 下午2:11
# @Author  : Administrator
# @Site    : 
# @Project : wltools
# @File    : wltools//network_offline_monitor.py
# @Software: PyCharm
# @Change Activity: 2025/5/14 下午3:11
import subprocess
import datetime
import threading
import winsound
import win32con
import win32gui
import os
import configparser
import re
import sys
from typing import List, Dict, Tuple
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import PhotoImage


def write_log(filename, message, mode='a', encoding='utf-8'):
    """
    写入日志
    :param mode: 追加模式
    :param encoding: 字符编码
    :param filename: 文件名
    :param message: 内容
    :return:
    """
    with open(filename, mode=mode, encoding=encoding) as f:
        f.write(message)


class NetworkMonitorGUI:
    def __init__(self, monitor: 'NetworkMonitor'):
        self.monitor = monitor
        self.root = tk.Tk()
        self.root.title("网络监控")

        # 设置窗口大小并居中
        window_width = 1000
        window_height = 860
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")

        # 设置窗口关闭事件处理
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # 设置窗口图标
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon', 'network-switch.png')
        if os.path.exists(icon_path):
            icon = PhotoImage(file=icon_path)
            self.root.iconphoto(True, icon)

        # 创建主框架
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # 创建标签
        self.ip_list_label = ttk.Label(self.main_frame, text="正在监控的IP列表：")
        self.ip_list_label.pack(pady=5)

        # 添加说明行标签
        self.ip_list_description = (
            ttk.Label(self.main_frame,
                      text="说明：下方显示所有正在被监控的IP地址，可以通过下方按钮添加或移除IP。如果某个IP超出连续丢包次数限制后自动停止监控，"
                           "下方IP列表中一段时间后会自动删除该IP。\n各配置项及说明参照程序目录下的config.ini文件。有些情况会出现程序卡死情况，"
                           "需要观察底部最后监控时间，间隔30秒刷新一次，如长时间未更新说明卡死。",
                      foreground="gray"))
        self.ip_list_description.pack(pady=(0, 5))

        # 创建IP列表显示框
        self.ip_listbox_frame = ttk.Frame(self.main_frame)
        self.ip_listbox_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        self.ip_listbox = tk.Listbox(self.ip_listbox_frame)
        self.ip_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.scrollbar = ttk.Scrollbar(self.ip_listbox_frame, orient=tk.VERTICAL, command=self.ip_listbox.yview)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.ip_listbox.configure(yscrollcommand=self.scrollbar.set)
        self.ip_listbox.pack(fill=tk.BOTH, expand=True, pady=10)

        # 创建控制台输出显示区域
        self.console_label = ttk.Label(self.main_frame, text="控制台输出：")
        self.console_label.pack(pady=5)

        self.console_frame = ttk.Frame(self.main_frame)
        self.console_frame.pack(fill=tk.BOTH, expand=True)

        self.console_text = tk.Text(self.console_frame, wrap=tk.WORD)
        self.console_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.console_scrollbar = ttk.Scrollbar(self.console_frame, orient=tk.VERTICAL, command=self.console_text.yview)
        self.console_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.console_text.configure(yscrollcommand=self.console_scrollbar.set)

        # 重定向标准输出到文本框
        class StdoutRedirector:
            def __init__(self, text_widget):
                self.text_widget = text_widget

            def write(self, message):
                self.text_widget.insert(tk.END, message)
                self.text_widget.see(tk.END)
                sys.__stdout__.write(message)

            def flush(self):
                pass

        sys.stdout = StdoutRedirector(self.console_text)

        # 创建按钮框架
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(fill=tk.X, pady=10)

        # 添加IP按钮
        self.add_button = ttk.Button(self.button_frame, text="添加IP", command=self.add_ip)
        self.add_button.pack(side=tk.LEFT, padx=10)

        # 移除IP按钮
        self.remove_button = ttk.Button(self.button_frame, text="移除IP", command=self.remove_ip)
        self.remove_button.pack(side=tk.LEFT, padx=10)

        # 创建第二个按钮框架
        self.button_frame2 = ttk.Frame(self.main_frame)
        self.button_frame2.pack(fill=tk.X, pady=10)

        # 打开日志文件夹按钮
        self.open_logs_button = ttk.Button(self.button_frame2, text="打开日志文件夹", command=self.open_logs_dir)
        self.open_logs_button.pack(side=tk.LEFT, padx=10)

        # 打开程序目录按钮
        self.open_program_dir_button = ttk.Button(self.button_frame2, text="打开程序目录",
                                                  command=self.open_program_dir)
        self.open_program_dir_button.pack(side=tk.LEFT, padx=10)

        # 创建第三个按钮框架
        self.button_frame3 = ttk.Frame(self.main_frame)
        self.button_frame3.pack(fill=tk.X, pady=10)

        # 监控状态切换按钮
        self.monitor_toggle_button = ttk.Button(
            self.button_frame3,
            text="停止监控",
            command=self.toggle_monitoring,
            style="Toggle.TButton"
        )
        self.monitor_toggle_button.pack(side=tk.LEFT, padx=10)

        # 监控状态标签
        self.monitor_status_label = ttk.Label(
            self.button_frame3,
            text="监控状态: 运行中",
            foreground="green"
        )
        self.monitor_status_label.pack(side=tk.LEFT, padx=10)

        # 添加最后监控时间标签
        self.last_monitor_time_label = ttk.Label(
            self.button_frame3,
            text="最后监控时间: --",
            foreground="blue"
        )
        self.last_monitor_time_label.pack(side=tk.LEFT, padx=10)

        # 输出初始信息到控制台
        sys.stdout.write(f"初始监控IP列表: {self.monitor.ip_addresses}\n")
        logs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
        sys.stdout.write(f"日志文件夹路径: {logs_dir}\n")
        for ip in self.monitor.ip_addresses:
            log_file = self.monitor.get_log_file(ip)
            sys.stdout.write(f"IP {ip} 的日志文件路径: {log_file}\n")

        # 启动定时更新时间
        self.update_last_monitor_time_and_update_ip_list()

    def update_last_monitor_time_and_update_ip_list(self):
        # 获取所有日志文件的最后修改时间
        logs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
        latest_time = None
        if os.path.exists(logs_dir):
            for fname in os.listdir(logs_dir):
                if fname.endswith('.txt'):
                    fpath = os.path.join(logs_dir, fname)
                    mtime = os.path.getmtime(fpath)
                    if (latest_time is None) or (mtime > latest_time):
                        latest_time = mtime
        if latest_time:
            dt = datetime.datetime.fromtimestamp(latest_time)
            self.last_monitor_time_label.config(text=f"最后监控时间: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            self.last_monitor_time_label.config(text="最后监控时间: --")
            
        # 从配置文件读取更新间隔，默认30秒
        update_interval = 30000  # 默认30秒
        try:
            config = configparser.ConfigParser()
            config.read('config_offline.ini', encoding='utf-8')
            update_interval = config.getint('alarm', 'last_monitor_update_interval') * 1000  # 转换为毫秒
        except Exception:
            pass
            
        # 使用配置的间隔时间刷新
        self.root.after(update_interval, self.update_last_monitor_time_and_update_ip_list)
        
        # 更新IP列表显示
        self.update_ip_list()

        # 初始化样式
        self.style = ttk.Style()
        self.style.configure("Toggle.TButton", foreground="red")

        # 监控状态标志
        self.is_monitoring = True

    def update_ip_list(self):
        self.ip_listbox.delete(0, tk.END)
        for ip in self.monitor.ip_addresses:
            name = self.monitor.ip_names.get(ip, "")
            if name:
                display = f"{ip}（{name}）"
            else:
                display = ip
            self.ip_listbox.insert(tk.END, display)

    def add_ip(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("添加IP")
        dialog.geometry("600x400")

        ttk.Label(dialog, text="请输入IP地址：").pack(pady=5)
        entry = ttk.Entry(dialog)
        entry.pack(pady=5)

        # 新增：名称输入框
        ttk.Label(dialog, text="请输入名称（可选）：").pack(pady=5)
        name_entry = ttk.Entry(dialog)
        name_entry.pack(pady=5)

        def confirm():
            ip = entry.get().strip()
            name = name_entry.get().strip()
            if ip:
                if self.monitor.add_ip(ip):
                    # 新增：如果填写了名称，加入ip_names
                    if name:
                        self.monitor.ip_names[ip] = name
                    self.update_ip_list()
                    dialog.destroy()
                    messagebox.showinfo("成功", f"已添加IP：{ip}")
                else:
                    messagebox.showerror("错误", "IP已存在或格式不正确")

        ttk.Button(dialog, text="确定", command=confirm).pack(pady=5)

    def remove_ip(self):
        selection = self.ip_listbox.curselection()
        if selection:
            ip = self.ip_listbox.get(selection[0])
            # 从显示文本中提取IP
            ip_to_remove = ip.split('（')[0].strip() if '（' in ip else ip.strip()
            if messagebox.askyesno("确认", f"确定要移除IP {ip_to_remove} 吗？"):
                # 在后台线程中处理IP移除操作
                def remove_ip_thread():
                    if self.monitor.remove_ip(ip_to_remove):
                        # 使用after方法在主线程中更新UI
                        self.root.after(0, lambda: [
                            self.update_ip_list(),
                            messagebox.showinfo("成功", f"已移除IP：{ip_to_remove}")
                        ])

                threading.Thread(target=remove_ip_thread, daemon=True).start()
        else:
            messagebox.showwarning("警告", "请先选择要移除的IP")

    def open_logs_dir(self):
        logs_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        os.startfile(logs_dir)

    def open_program_dir(self):
        program_dir = os.path.dirname(os.path.abspath(__file__))
        os.startfile(program_dir)

    def toggle_monitoring(self):
        """切换监控状态"""
        if self.is_monitoring:
            # 停止监控
            self.monitor.stop_monitoring()
            self.monitor_toggle_button.config(text="启动监控")
            self.monitor_status_label.config(text="监控状态: 已停止", foreground="red")
            self.style.configure("Toggle.TButton", foreground="green")
            self.is_monitoring = False
        else:
            # 启动监控
            threading.Thread(target=self.monitor.start_monitoring, daemon=True).start()
            self.monitor_toggle_button.config(text="停止监控")
            self.monitor_status_label.config(text="监控状态: 运行中", foreground="green")
            self.style.configure("Toggle.TButton", foreground="red")
            self.is_monitoring = True

    def on_closing(self):
        if messagebox.askokcancel("退出", "确定要退出吗？所有监控将停止。"):
            self.monitor.stop_monitoring()
            self.root.destroy()

    def run(self):
        self.root.mainloop()


class NetworkMonitor:
    def __init__(
            self,
            ip_addresses: List[str],
            alarm_threshold: int = 6,
            alarm_frequency: int = 1000,
            alarm_duration: int = 1000,
            show_message_box: bool = True,
            enable_sound: bool = True,
            ip_names: Dict[str, str] = None  # 新增参数
    ):
        self.ip_addresses = ip_addresses
        self.consecutive_losses: Dict[str, int] = {
            ip: 0 for ip in ip_addresses
        }
        self.alarm_threshold = alarm_threshold
        self.alarm_frequency = alarm_frequency
        self.alarm_duration = alarm_duration
        self.show_message_box = show_message_box
        self.enable_sound = enable_sound
        self.ip_names = ip_names or {}  # 新增
        try:
            config = configparser.ConfigParser()
            config.read('config_offline.ini', encoding='utf-8')
            self.show_message_box = config.getboolean('alarm', 'show_message_box')
            self.enable_sound = config.getboolean('alarm', 'enable_sound')
        except Exception:
            pass

        self.threads: Dict[str, threading.Thread] = {}
        self.stop_flags: Dict[str, bool] = {ip: False for ip in ip_addresses}
        # 初始化全局日志文件路径
        self.global_log_file = self.get_global_log_file()
        # 从配置文件读取最大连续丢包次数
        self.max_consecutive_loss = 500
        try:
            config = configparser.ConfigParser()
            config.read('config_offline.ini', encoding='utf-8')
            self.max_consecutive_loss = config.getint('alarm', 'max_consecutive_loss')
        except Exception:
            pass

    def get_global_log_file(self) -> str:
        # 确保logs目录存在
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        date_str = datetime.datetime.now().strftime('%Y%m%d')
        filename = f'offline_console_{date_str}.txt'
        return os.path.join(logs_dir, filename)

    def get_log_file(self, ip: str) -> str:
        # 确保logs目录存在
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        date_str = datetime.datetime.now().strftime('%Y%m%d')
        filename = f'offline_log_{ip.replace(".", "_")}_{date_str}.txt'
        return os.path.join(logs_dir, filename)

    def ping_ip(self, ip: str) -> Tuple[bool, Dict[str, any]]:
        try:
            timeout = 1000  # 默认超时时间
            try:
                config = configparser.ConfigParser()
                config.read('config_offline.ini', encoding='utf-8')
                timeout = config.getint('alarm', 'timeout')
            except Exception:
                pass

            result = subprocess.run(
                ['ping', '-n', '1', '-w', str(timeout), ip],
                capture_output=True,
                text=True)

            # 解析ping命令的输出
            output = result.stdout
            details = {
                'success': result.returncode == 0,
                'time_ms': None,
                'ttl': None,
                'bytes': None,
                'raw_output': output
            }

            if result.returncode == 0:
                # 提取响应时间
                time_match = re.search(r'时间[<=]([0-9]+)ms', output)
                if time_match:
                    details['time_ms'] = int(time_match.group(1))

                # 提取TTL值
                ttl_match = re.search(r'TTL=([0-9]+)', output)
                if ttl_match:
                    details['ttl'] = int(ttl_match.group(1))

                # 提取字节数
                bytes_match = re.search(r'字节=([0-9]+)', output)
                if bytes_match:
                    details['bytes'] = int(bytes_match.group(1))

            return result.returncode == 0, details
        except Exception as e:
            error_msg = f"Ping {ip} failed with error: {e}"
            sys.stdout.write(error_msg + '\n')
            sys.stdout.flush()
            # 记录错误到全局日志文件
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            write_log(self.global_log_file, f"[{timestamp}] {error_msg}\n")
            return False, {'success': False, 'error': str(e)}

    def get_ip_display(self, ip: str) -> str:
        """返回IP（名称）格式的显示字符串"""
        name = self.ip_names.get(ip, "")
        if name:
            return f"{ip}（{name}）"
        return ip

    def log_result(self, ip: str, is_reachable: bool, details: dict = None):
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        status = '正常' if is_reachable else '丢包'

        # 构建详细的日志信息
        log_parts = [f"[{timestamp}] IP: {self.get_ip_display(ip)} - 状态: {status}"]

        if details and is_reachable:
            if details.get('time_ms') is not None:
                log_parts.append(f"响应时间: {details['time_ms']}ms")
            if details.get('ttl') is not None:
                log_parts.append(f"TTL: {details['ttl']}")
            if details.get('bytes') is not None:
                log_parts.append(f"字节数: {details['bytes']}")
        elif details and not is_reachable and details.get('error'):
            log_parts.append(f"错误: {details['error']}")

        log_entry = " - ".join(log_parts) + "\n"

        # 写入单个IP的日志文件
        log_file = self.get_log_file(ip)
        write_log(log_file, log_entry)

        # 只有当ping失败（丢包）时才写入全局日志文件
        if not is_reachable:
            write_log(self.global_log_file, log_entry)

        if not is_reachable:
            self.consecutive_losses[ip] += 1
            if self.consecutive_losses[ip] >= self.max_consecutive_loss:
                # 记录达到最大连续丢包次数的信息
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                max_loss_msg = f"警告：IP {self.get_ip_display(ip)} 在 {timestamp} 已连续丢包 {self.consecutive_losses[ip]} 次，超过最大限制 {self.max_consecutive_loss} 次，已自动停止监控！"
                sys.stdout.write(max_loss_msg + '\n')
                sys.stdout.flush()
                write_log(self.global_log_file, f"[{timestamp}] {max_loss_msg}\n")
                # 显示不会自动关闭的消息框
                if self.show_message_box:
                    messagebox.showerror("严重网络故障", max_loss_msg)
                # 停止该IP的监控
                self.remove_ip(ip)
            elif self.consecutive_losses[ip] >= self.alarm_threshold:
                self.trigger_alarm(ip)
        else:
            self.consecutive_losses[ip] = 0

    def trigger_alarm(self, ip: str):
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        alarm_message = f"警告：IP {self.get_ip_display(ip)} 在 {timestamp} 已连续丢包 {self.consecutive_losses[ip]} 次！"
        sys.stdout.write(alarm_message + '\n')
        sys.stdout.flush()
        # 根据配置决定是否播放警告声音
        if self.enable_sound:
            winsound.Beep(self.alarm_frequency, self.alarm_duration)

        # 根据配置决定是否显示消息框
        if self.show_message_box:
            # 在新线程中显示消息框并设置定时器自动关闭
            def show_message_box():
                # 从配置文件读取消息框自动关闭时间，默认3秒
                message_box_timeout = 3.0
                try:
                    config = configparser.ConfigParser()
                    config.read('config_offline.ini', encoding='utf-8')
                    message_box_timeout = config.getfloat('alarm', 'message_box_timeout')
                except Exception:
                    pass

                def close_message_box():
                    try:
                        # 查找消息框窗口
                        dialog = win32gui.FindWindow("#32770", "网络监控警告")
                        if dialog:
                            win32gui.PostMessage(dialog, win32con.WM_CLOSE, 0, 0)
                    except Exception as e:
                        sys.stdout.write(f"关闭消息框时出错: {e}\n")
                        sys.stdout.flush()

                # 先启动定时器
                timer = threading.Timer(message_box_timeout, close_message_box)
                timer.daemon = True
                timer.start()

                # 再显示消息框
                hwnd = win32gui.MessageBox(
                    0,
                    alarm_message,
                    "网络监控警告",
                    win32con.MB_ICONWARNING
                )

            threading.Thread(target=show_message_box, daemon=True).start()

        # 写入单个IP的日志文件
        log_file = self.get_log_file(ip)
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        write_log(log_file, f"[{timestamp}] {alarm_message}\n")

        # 同时写入全局日志文件
        write_log(self.global_log_file, f"[{timestamp}] {alarm_message}\n")

    def monitor_ip(self, ip: str):
        log_file = self.get_log_file(ip)
        start_message = f"开始监控IP: {self.get_ip_display(ip)}，监控结果将保存到 {log_file}"
        sys.stdout.write(start_message + '\n')
        sys.stdout.flush()

        # 将监控启动信息写入全局日志文件
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        write_log(self.global_log_file, f"[{timestamp}] {start_message}\n")
        write_log(self.global_log_file, f"[{timestamp}] 单独日志文件路径: {log_file}\n")

        interval = 1  # 默认间隔时间为1秒
        try:
            config = configparser.ConfigParser()
            config.read('config_offline.ini', encoding='utf-8')
            interval = config.getint('alarm', 'interval')
        except Exception:
            pass

        while not self.stop_flags[ip]:
            try:
                is_reachable, details = self.ping_ip(ip)
                self.log_result(ip, is_reachable, details)
                # 根据配置的间隔时间暂停
                if not self.stop_flags[ip]:
                    # 使用Event对象进行更精确的时间控制
                    event = threading.Event()
                    event.wait(interval)
            except Exception as e:
                error_msg = f"监控IP {ip} 时发生异常: {e}"
                sys.stdout.write(error_msg + '\n')
                sys.stdout.flush()
                # 记录错误到全局日志文件
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                write_log(self.global_log_file, f"[{timestamp}] {error_msg}\n")
                # 记录到IP特定的日志文件
                write_log(log_file, f"[{timestamp}] {error_msg}\n")

                
                # def show_warning():
                #     messagebox.showwarning("监控中断", f"IP {ip} 的监控发生中断，正在尝试重新启动监控...")

                # threading.Thread(target=show_warning, daemon=True).start()

                # 重新启动监控线程，后面这段代码可能不起作用，未验证
                if not self.stop_flags[ip]:
                    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    restart_msg = f"[{timestamp}] IP {ip} 的监控发生中断，正在尝试重新启动监控..."
                    sys.stdout.write(restart_msg + '\n')
                    sys.stdout.flush()

                    write_log(self.global_log_file, f"{restart_msg}\n")
                    # 短暂暂停后重新启动监控
                    event = threading.Event()
                    event.wait(interval)
                    # 递归调用自身重新启动监控
                    return self.monitor_ip(ip)

    def start_monitoring(self):
        # 记录监控启动信息到全局日志文件
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        start_message = f"开始网络监控，监控IP列表: {', '.join(self.ip_addresses)}"
        sys.stdout.write(start_message + '\n')
        sys.stdout.flush()
        write_log(self.global_log_file, f"[{timestamp}] {start_message}\n")

        for ip in self.ip_addresses:
            self.stop_flags[ip] = False
            thread = threading.Thread(target=self.monitor_ip, args=(ip,))
            self.threads[ip] = thread
            thread.start()

        try:
            # 等待所有线程完成
            for thread in self.threads.values():
                thread.join()
        except KeyboardInterrupt:
            sys.stdout.write("\n正在停止所有监控...\n")
            sys.stdout.flush()
            self.stop_monitoring()

    def stop_monitoring(self):
        for ip in self.ip_addresses:
            self.stop_flags[ip] = True
        for thread in self.threads.values():
            thread.join()

        # 记录监控停止信息到全局日志文件
        stop_message = "所有监控已停止"
        sys.stdout.write(stop_message + '\n')
        sys.stdout.flush()
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        write_log(self.global_log_file, f"[{timestamp}] {stop_message}\n")

    def validate_ip(self, ip: str) -> Tuple[bool, str]:
        """验证IP地址格式

        Args:
            ip: 要验证的IP地址

        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        # 移除首尾空白字符
        ip = ip.strip()

        # 检查是否为空
        if not ip:
            return False, "IP地址不能为空"

        # 尝试验证IPv4地址
        try:
            # 分割IP地址
            parts = ip.split('.')
            if len(parts) != 4:
                return False, "IPv4地址必须包含4个数字段"

            # 验证每个部分
            for part in parts:
                if not part.isdigit():
                    return False, "IPv4地址每个段必须是数字"
                num = int(part)
                if num < 0 or num > 255:
                    return False, "IPv4地址每个段必须在0-255之间"

            return True, ""
        except Exception:
            # 如果不是有效的IPv4地址，尝试验证IPv6地址
            try:
                # 分割IPv6地址
                if ':' not in ip:
                    return False, "无效的IP地址格式"

                parts = ip.split(':')
                if len(parts) > 8:
                    return False, "IPv6地址最多包含8个段"

                # 验证每个部分
                for part in parts:
                    if not part and not ('' in parts and parts.count('') <= 2):
                        return False, "IPv6地址格式错误"
                    if part and not all(c in '0123456789ABCDEFabcdef' for c in part):
                        return False, "IPv6地址只能包含十六进制数字"
                    if part and len(part) > 4:
                        return False, "IPv6地址每个段最多4个字符"

                return True, ""
            except Exception:
                return False, "无效的IP地址格式"

    def add_ip(self, ip: str):
        """添加新的IP到监控列表"""
        if ip in self.ip_addresses:
            sys.stdout.write(f"IP {self.get_ip_display(ip)} 已在监控列表中\n")
            sys.stdout.flush()
            return False

        # 验证IP地址格式
        is_valid, error_msg = self.validate_ip(ip)
        if not is_valid:
            sys.stdout.write(f"IP地址格式错误: {error_msg}\n")
            sys.stdout.flush()
            return False

        # 添加IP到监控列表
        self.ip_addresses.append(ip)
        self.consecutive_losses[ip] = 0
        self.stop_flags[ip] = False
        # 新增：查找名称
        if hasattr(self, 'ip_names') and ip not in self.ip_names:
            self.ip_names[ip] = ""

        # 启动新的监控线程
        thread = threading.Thread(target=self.monitor_ip, args=(ip,))
        self.threads[ip] = thread
        thread.start()

        # 记录添加操作到日志
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"添加新IP到监控列表: {self.get_ip_display(ip)}"
        sys.stdout.write(log_message + '\n')
        sys.stdout.flush()
        write_log(self.global_log_file, f"[{timestamp}] {log_message}\n")

        return True

    def remove_ip(self, ip: str):
        """从监控列表中移除IP"""
        if ip not in self.ip_addresses:
            sys.stdout.write(f"IP {self.get_ip_display(ip)} 不在监控列表中\n")
            sys.stdout.flush()
            return False

        # 从监控列表中移除IP
        self.ip_addresses.remove(ip)
        if ip in self.consecutive_losses:
            del self.consecutive_losses[ip]
        if ip in self.stop_flags:
            del self.stop_flags[ip]
        # 新增：同步删除名称
        if hasattr(self, 'ip_names') and ip in self.ip_names:
            del self.ip_names[ip]

        # 记录移除操作到日志
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"从监控列表中移除IP: {self.get_ip_display(ip)}"
        sys.stdout.write(log_message + '\n')
        sys.stdout.flush()

        write_log(self.global_log_file, f"[{timestamp}] {log_message}\n")

        # 停止监控线程
        self.stop_flags[ip] = True
        if ip in self.threads:
            self.threads[ip].join()
            del self.threads[ip]

        return True


def main():
    # 从配置文件中获取IP地址列表文件路径
    ip_file = 'ip.txt'  # 默认值
    try:
        config = configparser.ConfigParser()
        config.read('config_offline.ini', encoding='utf-8')
        ip_file = config.get('alarm', 'ip_file')
    except Exception as e:
        sys.stdout.write(f"读取IP文件路径配置时发生错误: {e}，使用默认值ip.txt\n")
        sys.stdout.flush()

    # 读取IP地址列表和名称
    ip_addresses = []
    ip_names = {}
    try:
        with open(ip_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        last_comment = ""
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                if line.startswith('#'):
                    last_comment = line.lstrip('#').strip()
                continue
            ip = line
            ip_addresses.append(ip)
            ip_names[ip] = last_comment
            last_comment = ""
        if not ip_addresses:
            sys.stdout.write("警告：IP地址列表为空！\n")
            sys.stdout.flush()
            return
    except FileNotFoundError:
        sys.stdout.write(f"错误：找不到IP地址列表文件 {ip_file}\n")
        sys.stdout.flush()
        return
    except Exception as e:
        sys.stdout.write(f"错误：读取IP地址列表文件时发生错误: {e}\n")
        sys.stdout.flush()
        return

    # 从配置文件中读取配置参数
    alarm_threshold = 6
    alarm_frequency = 1000
    alarm_duration = 1000
    show_message_box = True
    enable_sound = True
    try:
        config = configparser.ConfigParser()
        config.read('config_offline.ini', encoding='utf-8')
        alarm_threshold = config.getint('alarm', 'threshold')
        alarm_frequency = config.getint('alarm', 'frequency')
        alarm_duration = config.getint('alarm', 'duration')
        show_message_box = config.getboolean('alarm', 'show_message_box')
        enable_sound = config.getboolean('alarm', 'enable_sound')
    except FileNotFoundError:
        print("未找到config.ini配置文件，使用默认配置参数")
    except Exception as e:
        print(f"读取配置文件时发生错误: {e}，使用默认配置参数")

    monitor = NetworkMonitor(
        ip_addresses,
        alarm_threshold,
        alarm_frequency,
        alarm_duration,
        show_message_box,
        enable_sound,
        ip_names  # 新增
    )

    # 启动监控线程
    monitor_thread = threading.Thread(target=monitor.start_monitoring)
    monitor_thread.daemon = True
    monitor_thread.start()

    # 启动GUI界面
    gui = NetworkMonitorGUI(monitor)
    gui.run()


if __name__ == '__main__':
    main()
