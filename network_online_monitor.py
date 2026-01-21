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

class NetworkOnlineMonitorGUI:
    def __init__(self, monitor: 'NetworkOnlineMonitor'):
        self.monitor = monitor
        self.root = tk.Tk()
        self.root.title("IP上线监控")
        window_width = 1000
        window_height = 860
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon', 'network-switch.png')
        if os.path.exists(icon_path):
            icon = PhotoImage(file=icon_path)
            self.root.iconphoto(True, icon)
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        self.ip_list_label = ttk.Label(self.main_frame, text="正在监控的IP列表：")
        self.ip_list_label.pack(pady=5)
        self.ip_list_description = ttk.Label(self.main_frame, text="说明：下方显示所有正在被监控的IP地址，只有当某IP由离线变为在线时才会报警。", foreground="gray")
        self.ip_list_description.pack(pady=(0, 5))
        self.ip_listbox_frame = ttk.Frame(self.main_frame)
        self.ip_listbox_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        self.ip_listbox = tk.Listbox(self.ip_listbox_frame)
        self.ip_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar = ttk.Scrollbar(self.ip_listbox_frame, orient=tk.VERTICAL, command=self.ip_listbox.yview)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.ip_listbox.configure(yscrollcommand=self.scrollbar.set)
        self.ip_listbox.pack(fill=tk.BOTH, expand=True, pady=10)
        self.console_label = ttk.Label(self.main_frame, text="控制台输出：")
        self.console_label.pack(pady=5)
        self.console_frame = ttk.Frame(self.main_frame)
        self.console_frame.pack(fill=tk.BOTH, expand=True)
        self.console_text = tk.Text(self.console_frame, wrap=tk.WORD)
        self.console_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.console_scrollbar = ttk.Scrollbar(self.console_frame, orient=tk.VERTICAL, command=self.console_text.yview)
        self.console_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.console_text.configure(yscrollcommand=self.console_scrollbar.set)
        # 新增：定义tag样式
        self.console_text.tag_configure('online', background='#d4f7d4')  # 绿色背景
        self.console_text.tag_configure('offline', background='#ffd6d6')  # 红色背景
        class StdoutRedirector:
            def __init__(self, text_widget):
                self.text_widget = text_widget
            def write(self, message):
                # 检查内容，决定用哪个tag
                if '状态: 上线' in message or '已上线' in message:
                    self.text_widget.insert(tk.END, message, 'online')
                elif '状态: 离线' in message or '掉线' in message:
                    self.text_widget.insert(tk.END, message, 'offline')
                else:
                    self.text_widget.insert(tk.END, message)
                self.text_widget.see(tk.END)
                sys.__stdout__.write(message)
            def flush(self):
                pass
        sys.stdout = StdoutRedirector(self.console_text)
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.pack(fill=tk.X, pady=10)
        self.add_button = ttk.Button(self.button_frame, text="添加IP", command=self.add_ip)
        self.add_button.pack(side=tk.LEFT, padx=10)
        self.remove_button = ttk.Button(self.button_frame, text="移除IP", command=self.remove_ip)
        self.remove_button.pack(side=tk.LEFT, padx=10)
        self.button_frame2 = ttk.Frame(self.main_frame)
        self.button_frame2.pack(fill=tk.X, pady=10)
        self.open_logs_button = ttk.Button(self.button_frame2, text="打开日志文件夹", command=self.open_logs_dir)
        self.open_logs_button.pack(side=tk.LEFT, padx=10)
        self.open_program_dir_button = ttk.Button(self.button_frame2, text="打开程序目录", command=self.open_program_dir)
        self.open_program_dir_button.pack(side=tk.LEFT, padx=10)
        self.button_frame3 = ttk.Frame(self.main_frame)
        self.button_frame3.pack(fill=tk.X, pady=10)
        self.monitor_toggle_button = ttk.Button(
            self.button_frame3, 
            text="停止监控", 
            command=self.toggle_monitoring,
            style="Toggle.TButton"
        )
        self.monitor_toggle_button.pack(side=tk.LEFT, padx=10)
        self.monitor_status_label = ttk.Label(
            self.button_frame3, 
            text="监控状态: 运行中",
            foreground="green"
        )
        self.monitor_status_label.pack(side=tk.LEFT, padx=10)
        self.last_monitor_time_label = ttk.Label(
            self.button_frame3,
            text="最后监控时间: --",
            foreground="blue"
        )
        self.last_monitor_time_label.pack(side=tk.LEFT, padx=10)
        self.update_last_monitor_time()
        # 让monitor可以回调GUI输出
        self.monitor.gui_callback = self.console_write_with_tag
    def update_last_monitor_time(self):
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
        update_interval = 30000
        try:
            config = configparser.ConfigParser()
            config.read('config_online.ini', encoding='utf-8')
            update_interval = config.getint('alarm', 'last_monitor_update_interval') * 1000
        except Exception:
            pass
        self.root.after(update_interval, self.update_last_monitor_time)
        self.update_ip_list()
        self.style = ttk.Style()
        self.style.configure("Toggle.TButton", foreground="red")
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
                def remove_ip_thread():
                    if self.monitor.remove_ip(ip_to_remove):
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
        if self.is_monitoring:
            self.monitor.stop_monitoring()
            self.monitor_toggle_button.config(text="启动监控")
            self.monitor_status_label.config(text="监控状态: 已停止", foreground="red")
            self.style.configure("Toggle.TButton", foreground="green")
            self.is_monitoring = False
        else:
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

    def console_write_with_tag(self, message, tag=None):
        if tag:
            self.console_text.insert(tk.END, message, tag)
        else:
            self.console_text.insert(tk.END, message)
        self.console_text.see(tk.END)

class NetworkOnlineMonitor:
    def __init__(
            self,
            ip_addresses: List[str],
            alarm_frequency: int = 1000,
            alarm_duration: int = 1000,
            show_message_box: bool = True,
            enable_sound: bool = True,
            ip_names: Dict[str, str] = None  # 新增参数
    ):
        self.ip_addresses = ip_addresses
        self.status: Dict[str, bool] = {ip: False for ip in ip_addresses}  # False=离线, True=在线
        self.alarm_frequency = alarm_frequency
        self.alarm_duration = alarm_duration
        self.show_message_box = show_message_box
        self.enable_sound = enable_sound
        self.ip_names = ip_names or {}  # 新增
        self.initial_status_printed = False  # 新增
        try:
            config = configparser.ConfigParser()
            config.read('config_online.ini', encoding='utf-8')
            self.show_message_box = config.getboolean('alarm', 'show_message_box')
            self.enable_sound = config.getboolean('alarm', 'enable_sound')
        except Exception:
            pass
        self.threads: Dict[str, threading.Thread] = {}
        self.stop_flags: Dict[str, bool] = {ip: False for ip in ip_addresses}
        self.global_log_file = self.get_global_log_file()
    def get_global_log_file(self) -> str:
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        date_str = datetime.datetime.now().strftime('%Y%m%d')
        filename = f'online_console_{date_str}.txt'
        return os.path.join(logs_dir, filename)
    def get_log_file(self, ip: str) -> str:
        logs_dir = 'logs'
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        date_str = datetime.datetime.now().strftime('%Y%m%d')
        filename = f'online_log_{ip.replace(".", "_")}_{date_str}.txt'
        return os.path.join(logs_dir, filename)
    def ping_ip(self, ip: str) -> Tuple[bool, dict]:
        try:
            timeout = 1000
            try:
                config = configparser.ConfigParser()
                config.read('config_online.ini', encoding='utf-8')
                timeout = config.getint('alarm', 'timeout')
            except Exception:
                pass
            result = subprocess.run(
                ['ping', '-n', '1', '-w', str(timeout), ip],
                capture_output=True,
                text=True)
            output = result.stdout
            details = {
                'success': result.returncode == 0,
                'raw_output': output
            }
            return result.returncode == 0, details
        except Exception as e:
            error_msg = f"Ping {ip} failed with error: {e}"
            sys.stdout.write(error_msg + '\n')
            sys.stdout.flush()
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            with open(self.global_log_file, 'a', encoding='utf-8') as f:
                f.write(f"[{timestamp}] {error_msg}\n")
            return False, {'success': False, 'error': str(e)}
    def log_result(self, ip: str, is_online: bool, details: dict = None):
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        status = '上线' if is_online else '离线'
        log_entry = f"[{timestamp}] IP: {self.get_ip_display(ip)} - 状态: {status}\n"
        log_file = self.get_log_file(ip)
        # 每个IP的单独log记录每次采集
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry)
        # 主log只在状态变化时记录
        if ip not in self.status or self.status[ip] != is_online:
            with open(self.global_log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
    def trigger_alarm(self, ip: str):
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        alarm_message = f"信息：IP {self.get_ip_display(ip)} 在 {timestamp} 已上线！"
        sys.stdout.write(alarm_message + '\n')
        sys.stdout.flush()
        if self.enable_sound:
            winsound.Beep(self.alarm_frequency, self.alarm_duration)
        if self.show_message_box:
            def show_message_box():
                message_box_timeout = 3.0
                try:
                    config = configparser.ConfigParser()
                    config.read('config_online.ini', encoding='utf-8')
                    message_box_timeout = config.getfloat('alarm', 'message_box_timeout')
                except Exception:
                    pass
                def close_message_box():
                    try:
                        dialog = win32gui.FindWindow("#32770", "IP上线警告")
                        if dialog:
                            win32gui.PostMessage(dialog, win32con.WM_CLOSE, 0, 0)
                    except Exception as e:
                        sys.stdout.write(f"关闭消息框时出错: {e}\n")
                        sys.stdout.flush()
                timer = threading.Timer(message_box_timeout, close_message_box)
                timer.daemon = True
                timer.start()
                win32gui.MessageBox(
                    0,
                    alarm_message,
                    "IP上线警告",
                    win32con.MB_ICONWARNING
                )
            threading.Thread(target=show_message_box, daemon=True).start()
        log_file = self.get_log_file(ip)
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {alarm_message}\n")
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {alarm_message}\n")
    def monitor_ip(self, ip: str):
        log_file = self.get_log_file(ip)
        start_message = f"开始监控IP: {self.get_ip_display(ip)}，监控结果将保存到 {log_file}"
        sys.stdout.write(start_message + '\n')
        sys.stdout.flush()
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {start_message}\n")
            f.write(f"[{timestamp}] 单独日志文件路径: {log_file}\n")
        interval = 1
        try:
            config = configparser.ConfigParser()
            config.read('config_online.ini', encoding='utf-8')
            interval = config.getfloat('alarm', 'interval')
        except Exception:
            pass
        while not self.stop_flags[ip]:
            try:
                is_online, details = self.ping_ip(ip)
                self.log_result(ip, is_online, details)
                # 只在由离线变为上线时报警
                if not self.status[ip] and is_online:
                    self.trigger_alarm(ip)
                # 新增：只在由在线变为离线时输出掉线提醒
                if self.status[ip] and not is_online:
                    offline_msg = f"提醒：IP {self.get_ip_display(ip)} 掉线（{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}）"
                    sys.stdout.write(offline_msg + '\n')
                    sys.stdout.flush()
                    # 写入日志文件
                    log_file = self.get_log_file(ip)
                    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    with open(log_file, 'a', encoding='utf-8') as f:
                        f.write(f"[{timestamp}] {offline_msg}\n")
                    with open(self.global_log_file, 'a', encoding='utf-8') as f:
                        f.write(f"[{timestamp}] {offline_msg}\n")
                self.status[ip] = is_online
                if not self.stop_flags[ip]:
                    event = threading.Event()
                    event.wait(interval)
            except Exception as e:
                error_msg = f"监控IP {ip} 时发生异常: {e}"
                sys.stdout.write(error_msg + '\n')
                sys.stdout.flush()
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                with open(self.global_log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{timestamp}] {error_msg}\n")
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(f"[{timestamp}] {error_msg}\n")
                def show_warning():
                    messagebox.showwarning("监控中断", f"IP {ip} 的监控发生中断，正在尝试重新启动监控...")
                threading.Thread(target=show_warning, daemon=True).start()
                if not self.stop_flags[ip]:
                    restart_msg = f"正在重新启动IP {ip} 的监控..."
                    sys.stdout.write(restart_msg + '\n')
                    sys.stdout.flush()
                    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    with open(self.global_log_file, 'a', encoding='utf-8') as f:
                        f.write(f"[{timestamp}] {restart_msg}\n")
                    event = threading.Event()
                    event.wait(interval)
                    return self.monitor_ip(ip)
    def start_monitoring(self):
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        start_message = f"开始IP上线监控，监控IP列表: {', '.join(self.ip_addresses)}"
        sys.stdout.write(start_message + '\n')
        sys.stdout.flush()
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {start_message}\n")
        # 新增：首次采集所有IP状态并输出
        if not self.initial_status_printed:
            self.print_initial_status()
        for ip in self.ip_addresses:
            self.stop_flags[ip] = False
            thread = threading.Thread(target=self.monitor_ip, args=(ip,))
            self.threads[ip] = thread
            thread.start()
        try:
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
        stop_message = "所有监控已停止"
        sys.stdout.write(stop_message + '\n')
        sys.stdout.flush()
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {stop_message}\n")
    def print_initial_status(self):
        """首次运行时输出所有IP的初始在线/离线状态"""
        results = []
        for ip in self.ip_addresses:
            is_online, _ = self.ping_ip(ip)
            self.status[ip] = is_online
            status_str = '上线' if is_online else '离线'
            timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            results.append((f"[{timestamp}] {self.get_ip_display(ip)} - 状态: {status_str}\n", status_str))
        output = "首次采集IP状态：\n"
        sys.stdout.write(output)
        sys.stdout.flush()
        # 新增：写入全局日志
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(output)
            for line, _ in results:
                f.write(line)
        # 新增：在GUI控制台按颜色输出
        if hasattr(self, 'gui_callback') and self.gui_callback:
            self.gui_callback(output, None)
            for line, status_str in results:
                tag = 'online' if status_str == '上线' else 'offline'
                self.gui_callback(line, tag)
        else:
            for line, _ in results:
                sys.stdout.write(line)
            sys.stdout.flush()
        self.initial_status_printed = True
    def validate_ip(self, ip: str) -> Tuple[bool, str]:
        ip = ip.strip()
        if not ip:
            return False, "IP地址不能为空"
        try:
            parts = ip.split('.')
            if len(parts) != 4:
                return False, "IPv4地址必须包含4个数字段"
            for part in parts:
                if not part.isdigit():
                    return False, "IPv4地址每个段必须是数字"
                num = int(part)
                if num < 0 or num > 255:
                    return False, "IPv4地址每个段必须在0-255之间"
            return True, ""
        except Exception:
            try:
                if ':' not in ip:
                    return False, "无效的IP地址格式"
                parts = ip.split(':')
                if len(parts) > 8:
                    return False, "IPv6地址最多包含8个段"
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
    def get_ip_display(self, ip: str) -> str:
        name = self.ip_names.get(ip, "")
        if name:
            return f"{ip}（{name}）"
        return ip
    def add_ip(self, ip: str):
        if ip in self.ip_addresses:
            sys.stdout.write(f"IP {self.get_ip_display(ip)} 已在监控列表中\n")
            sys.stdout.flush()
            return False
        is_valid, error_msg = self.validate_ip(ip)
        if not is_valid:
            sys.stdout.write(f"IP地址格式错误: {error_msg}\n")
            sys.stdout.flush()
            return False
        self.ip_addresses.append(ip)
        self.status[ip] = False
        self.stop_flags[ip] = False
        # 新增：查找名称
        if hasattr(self, 'ip_names') and ip not in self.ip_names:
            self.ip_names[ip] = ""
        thread = threading.Thread(target=self.monitor_ip, args=(ip,))
        self.threads[ip] = thread
        thread.start()
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"添加新IP到监控列表: {self.get_ip_display(ip)}"
        sys.stdout.write(log_message + '\n')
        sys.stdout.flush()
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {log_message}\n")
        return True
    def remove_ip(self, ip: str):
        if ip not in self.ip_addresses:
            sys.stdout.write(f"IP {self.get_ip_display(ip)} 不在监控列表中\n")
            sys.stdout.flush()
            return False
        self.stop_flags[ip] = True
        if ip in self.threads:
            self.threads[ip].join()
            del self.threads[ip]
        self.ip_addresses.remove(ip)
        if ip in self.status:
            del self.status[ip]
        if ip in self.stop_flags:
            del self.stop_flags[ip]
        # 新增：同步删除名称
        if hasattr(self, 'ip_names') and ip in self.ip_names:
            del self.ip_names[ip]
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"从监控列表中移除IP: {self.get_ip_display(ip)}"
        sys.stdout.write(log_message + '\n')
        sys.stdout.flush()
        with open(self.global_log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {log_message}\n")
        return True

def main():
    ip_file = 'ip.txt'
    try:
        config = configparser.ConfigParser()
        config.read('config_online.ini', encoding='utf-8')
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
    alarm_frequency = 1000
    alarm_duration = 1000
    show_message_box = True
    enable_sound = True
    try:
        config = configparser.ConfigParser()
        config.read('config_online.ini', encoding='utf-8')
        alarm_frequency = config.getint('alarm', 'frequency')
        alarm_duration = config.getint('alarm', 'duration')
        show_message_box = config.getboolean('alarm', 'show_message_box')
        enable_sound = config.getboolean('alarm', 'enable_sound')
    except FileNotFoundError:
        print("未找到config.ini配置文件，使用默认配置参数")
    except Exception as e:
        print(f"读取配置文件时发生错误: {e}，使用默认配置参数")
    monitor = NetworkOnlineMonitor(
        ip_addresses,
        alarm_frequency,
        alarm_duration,
        show_message_box,
        enable_sound,
        ip_names  # 新增
    )
    monitor_thread = threading.Thread(target=monitor.start_monitoring)
    monitor_thread.daemon = True
    monitor_thread.start()
    gui = NetworkOnlineMonitorGUI(monitor)
    gui.run()

if __name__ == '__main__':
    main() 