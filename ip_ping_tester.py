#!/usr/bin/env python
# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox, PhotoImage
from typing import List
import ipaddress
import threading
import queue
import subprocess
import platform
import time


class PingResult:
    def __init__(self, ip: str, is_reachable: bool, response_time: float = 0):
        self.ip = ip
        self.is_reachable = is_reachable
        self.response_time = response_time

class IPPingTesterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title('IP地址可达性测试工具')
        
        # 设置窗口大小并居中
        window_width = 800
        window_height = 600
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # 设置窗口图标
        icon = PhotoImage(file='icon/cloud-computing.png')
        self.root.iconphoto(True, icon)
        
        self.ping_results: List[PingResult] = []
        self.is_testing = False
        self.result_queue = queue.Queue()
        self.setup_ui()

    def setup_ui(self):
        # IP范围输入框架
        input_frame = ttk.LabelFrame(self.root, text='IP范围设置', padding='5')
        input_frame.pack(fill=tk.X, padx=5, pady=5)

        # 起始IP
        start_ip_frame = ttk.Frame(input_frame)
        start_ip_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(start_ip_frame, text='起始IP：').pack(side=tk.LEFT)
        self.start_ip_entry = ttk.Entry(start_ip_frame)
        self.start_ip_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 结束IP
        end_ip_frame = ttk.Frame(input_frame)
        end_ip_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(end_ip_frame, text='结束IP：').pack(side=tk.LEFT)
        self.end_ip_entry = ttk.Entry(end_ip_frame)
        self.end_ip_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 线程数设置
        thread_frame = ttk.Frame(input_frame)
        thread_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(thread_frame, text='线程数：').pack(side=tk.LEFT)
        self.thread_spinbox = ttk.Spinbox(thread_frame, from_=1, to=500, width=10)
        self.thread_spinbox.set(10)
        self.thread_spinbox.pack(side=tk.LEFT)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100)
        self.progress.pack(fill=tk.X, padx=5, pady=5)

        # 结果显示区域
        result_frame = ttk.LabelFrame(self.root, text='测试结果', padding='5')
        result_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 可达IP列表
        reachable_frame = ttk.LabelFrame(result_frame, text='可达IP', padding='5')
        reachable_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # 创建可达IP列表框和滚动条
        reachable_scrollbar = ttk.Scrollbar(reachable_frame)
        reachable_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.reachable_listbox = tk.Listbox(reachable_frame, yscrollcommand=reachable_scrollbar.set)
        self.reachable_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        reachable_scrollbar.config(command=self.reachable_listbox.yview)
        
        # 创建右键菜单
        self.reachable_menu = tk.Menu(self.root, tearoff=0)
        self.reachable_menu.add_command(label="复制IP", command=lambda: self.copy_ip(self.reachable_listbox))
        self.reachable_menu.add_command(label="保存IP到文件", command=lambda: self.save_ip_to_file(self.reachable_listbox))
        self.reachable_listbox.bind("<Button-3>", self.show_reachable_menu)

        # 不可达IP列表
        unreachable_frame = ttk.LabelFrame(result_frame, text='不可达IP', padding='5')
        unreachable_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # 创建不可达IP列表框和滚动条
        unreachable_scrollbar = ttk.Scrollbar(unreachable_frame)
        unreachable_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.unreachable_listbox = tk.Listbox(unreachable_frame, yscrollcommand=unreachable_scrollbar.set)
        self.unreachable_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        unreachable_scrollbar.config(command=self.unreachable_listbox.yview)
        
        # 创建右键菜单
        self.unreachable_menu = tk.Menu(self.root, tearoff=0)
        self.unreachable_menu.add_command(label="复制IP", command=lambda: self.copy_ip(self.unreachable_listbox))
        self.unreachable_menu.add_command(label="保存IP到文件", command=lambda: self.save_ip_to_file(self.unreachable_listbox))
        self.unreachable_listbox.bind("<Button-3>", self.show_unreachable_menu)

        # 保存文件设置框架
        save_frame = ttk.LabelFrame(self.root, text='保存文件设置', padding='5')
        save_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 文件名设置
        file_frame = ttk.Frame(save_frame)
        file_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(file_frame, text='保存文件名：').pack(side=tk.LEFT, padx=5)
        self.save_file = ttk.Entry(file_frame)
        self.save_file.insert(0, 'ip_cs.txt')
        self.save_file.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # 按钮区域
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        self.start_btn = ttk.Button(btn_frame, text='开始测试', command=self.start_test)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        self.stop_btn = ttk.Button(btn_frame, text='停止测试', command=self.stop_test, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='清除结果', command=self.clear_results).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='保存结果', command=self.save_results).pack(side=tk.LEFT, padx=5)

    def ping_ip(self, ip: str) -> PingResult:
        try:
            # 添加延时，避免过于频繁的ping请求
            time.sleep(0.1)
            
            if platform.system().lower() == 'windows':
                # Windows平台使用-n参数，增加超时时间
                cmd = ['ping', '-n', '1', '-w', '2000', ip]
                result = subprocess.run(cmd, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                # Linux/Unix平台使用-c参数
                cmd = ['ping', '-c', '1', '-W', '2', ip]
                result = subprocess.run(cmd, capture_output=True, text=True)
            is_reachable = result.returncode == 0
            
            # 提取响应时间（如果可达）
            response_time = 0
            if is_reachable:
                if platform.system().lower() == 'windows':
                    # Windows输出格式解析
                    for line in result.stdout.split('\n'):
                        if '时间=' in line:
                            time_str = line.split('时间=')[1].split('ms')[0]
                            response_time = float(time_str)
                            break
                else:
                    # Linux/Unix输出格式解析
                    for line in result.stdout.split('\n'):
                        if 'time=' in line:
                            time_str = line.split('time=')[1].split(' ')[0]
                            response_time = float(time_str)
                            break
            
            return PingResult(ip, is_reachable, response_time)
        except Exception:
            return PingResult(ip, False)

    def ping_worker(self, ip_queue: queue.Queue):
        while True:
            try:
                ip = ip_queue.get_nowait()
                if not self.is_testing:
                    break
                result = self.ping_ip(ip)
                self.result_queue.put(result)
            except queue.Empty:
                break
            finally:
                ip_queue.task_done()

    def update_results(self):
        try:
            while True:
                result = self.result_queue.get_nowait()
                if result.is_reachable:
                    self.reachable_listbox.insert(tk.END, 
                        f'{result.ip} (响应时间: {result.response_time:.1f}ms)')
                else:
                    self.unreachable_listbox.insert(tk.END, result.ip)
                self.ping_results.append(result)
                
                # 更新进度条
                progress = (len(self.ping_results) / self.total_ips) * 100
                self.progress_var.set(progress)
                
                # 检查是否完成
                if len(self.ping_results) >= self.total_ips:
                    self.finish_test()
                    break
        except queue.Empty:
            if self.is_testing:
                self.root.after(100, self.update_results)

    def validate_ip(self, ip_str: str) -> tuple[bool, str]:
        """验证IP地址格式"""
        try:
            if not ip_str:
                return False, '请输入IP地址'
            
            # 检查基本格式
            parts = ip_str.split('.')
            if len(parts) != 4:
                return False, 'IP地址必须是四段数字，以点分隔'
            
            # 检查每个部分是否为有效数字
            for part in parts:
                if not part.isdigit():
                    return False, 'IP地址每段必须是数字'
                num = int(part)
                if num < 0 or num > 255:
                    return False, 'IP地址每段必须在0-255之间'
            
            # 尝试转换为IP地址对象
            ipaddress.IPv4Address(ip_str)
            return True, ''
        except ValueError:
            return False, 'IP地址格式无效'

    def start_test(self):
        try:
            # 获取并验证IP范围
            start_ip = self.start_ip_entry.get().strip()
            end_ip = self.end_ip_entry.get().strip()
            
            # 验证起始IP
            is_valid, error_msg = self.validate_ip(start_ip)
            if not is_valid:
                raise ValueError(f'起始IP无效：{error_msg}')
            
            # 验证结束IP
            is_valid, error_msg = self.validate_ip(end_ip)
            if not is_valid:
                raise ValueError(f'结束IP无效：{error_msg}')
            
            # 转换为IP地址对象并比较范围
            start_ip_obj = ipaddress.IPv4Address(start_ip)
            end_ip_obj = ipaddress.IPv4Address(end_ip)

            if start_ip_obj > end_ip_obj:
                raise ValueError('起始IP必须小于或等于结束IP')

            # 清除之前的结果
            self.clear_results()
            
            # 准备IP队列
            ip_queue = queue.Queue()
            start_int = int(start_ip_obj)
            end_int = int(end_ip_obj)
            self.total_ips = end_int - start_int + 1

            for ip_int in range(start_int, end_int + 1):
                ip = str(ipaddress.IPv4Address(ip_int))
                ip_queue.put(ip)

            # 获取线程数
            try:
                thread_count = int(self.thread_spinbox.get())
                thread_count = max(1, min(thread_count, 500))
            except ValueError:
                thread_count = 10

            # 启动测试
            self.is_testing = True
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            
            # 创建工作线程
            self.threads = []
            for _ in range(thread_count):
                t = threading.Thread(target=self.ping_worker, args=(ip_queue,))
                t.daemon = True
                t.start()
                self.threads.append(t)

            # 启动结果更新
            self.update_results()

        except Exception as e:
            messagebox.showerror('错误', str(e))

    def stop_test(self):
        self.is_testing = False
        self.finish_test()

    def finish_test(self):
        self.is_testing = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        
        # 显示测试完成信息
        reachable_count = len([r for r in self.ping_results if r.is_reachable])
        total_count = len(self.ping_results)
        messagebox.showinfo('测试完成', 
            f'测试完成！\n可达IP数量：{reachable_count}\n不可达IP数量：{total_count - reachable_count}')

    def clear_results(self):
        self.reachable_listbox.delete(0, tk.END)
        self.unreachable_listbox.delete(0, tk.END)
        self.ping_results.clear()
        self.progress_var.set(0)

    def show_reachable_menu(self, event):
        # 先选中当前鼠标位置的列表项
        self.reachable_listbox.selection_clear(0, tk.END)
        index = self.reachable_listbox.nearest(event.y)
        self.reachable_listbox.selection_set(index)
        self.reachable_listbox.activate(index)
        try:
            self.reachable_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.reachable_menu.grab_release()
            
    def show_unreachable_menu(self, event):
        # 先选中当前鼠标位置的列表项
        self.unreachable_listbox.selection_clear(0, tk.END)
        index = self.unreachable_listbox.nearest(event.y)
        self.unreachable_listbox.selection_set(index)
        self.unreachable_listbox.activate(index)
        try:
            self.unreachable_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.unreachable_menu.grab_release()
            
    def copy_ip(self, listbox):
        selection = listbox.curselection()
        if selection:
            text = listbox.get(selection[0])
            ip = text.split()[0]  # 提取IP地址部分
            self.root.clipboard_clear()
            self.root.clipboard_append(ip)
            
    def save_ip_to_file(self, listbox):
        selection = listbox.curselection()
        if selection:
            text = listbox.get(selection[0])
            ip = text.split()[0]  # 提取IP地址部分
            save_file = self.save_file.get().strip()
            
            try:
                with open(save_file, 'a', encoding='utf-8') as f:
                    f.write(f'{ip}\n')
                messagebox.showinfo('成功', f'IP地址 {ip} 已追加保存到 {save_file}')
            except Exception as e:
                messagebox.showerror('错误', f'保存IP地址时出错：{str(e)}')
            
    def save_results(self):
        if not self.ping_results:
            messagebox.showwarning('警告', '没有可保存的测试结果')
            return

        try:
            save_file = self.save_file.get().strip()
            with open(save_file, 'w', encoding='utf-8') as f:
                f.write('# IP地址可达性测试结果\n\n')
                
                f.write('## 可达IP列表：\n')
                for result in self.ping_results:
                    if result.is_reachable:
                        f.write(f'{result.ip} (响应时间: {result.response_time:.1f}ms)\n')
                
                f.write('\n## 不可达IP列表：\n')
                for result in self.ping_results:
                    if not result.is_reachable:
                        f.write(f'{result.ip}\n')

            messagebox.showinfo('成功', f'测试结果已保存到 {save_file}')

        except Exception as e:
            messagebox.showerror('错误', f'保存结果时出错：{str(e)}')

def main():
    root = tk.Tk()
    app = IPPingTesterGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()