#!/usr/bin/env python
# -*- coding: utf-8 -*-
import ipaddress
import tkinter as tk
from tkinter import ttk, messagebox
from typing import List
import random
from tkinter import PhotoImage
import os


class NetworkRange:
    def __init__(self):
        self.start_ip = ''
        self.end_ip = ''
        self.ip_count = 0
        self.comment = ''

class IPGeneratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title('IP地址列表生成器')
        
        # 设置窗口大小并居中
        window_width = 800
        window_height = 600
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (window_width // 2)
        y = (screen_height // 2) - (window_height // 2)
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # 设置窗口图标
        icon = PhotoImage(file='icon/book.png')
        self.root.iconphoto(True, icon)
        
        self.networks: List[NetworkRange] = []
        self.setup_ui()

    def setup_ui(self):
        # 网段列表框架
        list_frame = ttk.LabelFrame(self.root, text='IP范围列表', padding='5')
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 网段列表
        self.network_listbox = tk.Listbox(list_frame, height=8)
        self.network_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 按钮框架
        btn_frame = ttk.Frame(list_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(btn_frame, text='添加IP范围', command=self.add_network).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='删除IP范围', command=self.remove_network).pack(side=tk.LEFT, padx=5)

        # 输出设置框架
        output_frame = ttk.LabelFrame(self.root, text='输出设置', padding='5')
        output_frame.pack(fill=tk.X, padx=5, pady=5)

        # 文件名设置
        file_frame = ttk.Frame(output_frame)
        file_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(file_frame, text='输出文件名：').pack(side=tk.LEFT, padx=5)
        self.output_file = ttk.Entry(file_frame)
        self.output_file.insert(0, 'ip_cs.txt')
        self.output_file.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # 文件模式选择
        mode_frame = ttk.Frame(output_frame)
        mode_frame.pack(fill=tk.X, padx=5, pady=5)
        self.write_mode = tk.StringVar(value='w')
        new_radio = ttk.Radiobutton(mode_frame, text='新建或覆盖文件', value='w', variable=self.write_mode)
        append_radio = ttk.Radiobutton(mode_frame, text='追加到文件', value='a', variable=self.write_mode)
        new_radio.pack(side=tk.LEFT, padx=5)
        append_radio.pack(side=tk.LEFT, padx=5)

        # 添加提示信息
        new_radio.bind('<Enter>', lambda e: self.show_tooltip(new_radio, '创建新文件，覆盖已存在的文件'))
        new_radio.bind('<Leave>', lambda e: self.hide_tooltip())
        append_radio.bind('<Enter>', lambda e: self.show_tooltip(append_radio, '将IP地址追加到现有文件末尾'))
        append_radio.bind('<Leave>', lambda e: self.hide_tooltip())

        # 生成按钮
        ttk.Button(self.root, text='生成IP列表txt文件', command=self.generate_ip_list).pack(pady=10)

    def show_tooltip(self, widget, text):
        x, y, _, _ = widget.bbox("insert")
        x += widget.winfo_rootx() + 25
        y += widget.winfo_rooty() + 20

        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")

        label = ttk.Label(self.tooltip, text=text, justify=tk.LEFT,
                         background="#ffffe0", relief=tk.SOLID, borderwidth=1)
        label.pack()

    def hide_tooltip(self):
        if hasattr(self, 'tooltip'):
            self.tooltip.destroy()

    def add_network(self):
        dialog = NetworkDialog(self.root)
        if dialog.result:
            network_range = NetworkRange()
            network_range.start_ip = dialog.start_ip
            network_range.end_ip = dialog.end_ip
            network_range.ip_count = dialog.ip_count
            network_range.comment = dialog.comment
            self.networks.append(network_range)
            self.update_network_list()

    def remove_network(self):
        selection = self.network_listbox.curselection()
        if selection:
            index = selection[0]
            self.networks.pop(index)
            self.update_network_list()

    def update_network_list(self):
        self.network_listbox.delete(0, tk.END)
        for network in self.networks:
            display_text = f'{network.start_ip} - {network.end_ip} (数量: {network.ip_count})'
            if network.comment:
                display_text += f' ({network.comment})'
            self.network_listbox.insert(tk.END, display_text)

    def generate_ip_list(self):
        if not self.networks:
            messagebox.showerror('错误', '请至少添加一个IP范围')
            return

        try:
            output_file = self.output_file.get()
            write_mode = self.write_mode.get()
            
            # 如果是追加模式，先检查文件是否存在
            if write_mode == 'a' and not os.path.exists(output_file):
                write_mode = 'w'  # 如果文件不存在，改为新建模式

            content = []
            if write_mode == 'w':
                content.append('# 此文件由IP地址列表生成器自动生成')

            for network in self.networks:
                content.append(f'\n# IP范围: {network.start_ip} - {network.end_ip}')
                if network.comment:
                    content.append(f'# 备注: {network.comment}')
                
                start_ip = int(ipaddress.IPv4Address(network.start_ip))
                end_ip = int(ipaddress.IPv4Address(network.end_ip))
                available_ips = list(range(start_ip, end_ip + 1))
                
                # 如果指定了IP数量且小于可用范围，随机选择指定数量的IP
                if 0 < network.ip_count <= len(available_ips):
                    selected_ips = random.sample(available_ips, network.ip_count)
                    selected_ips.sort()  # 排序以保持顺序
                else:
                    selected_ips = available_ips

                for ip_int in selected_ips:
                    ip = str(ipaddress.IPv4Address(ip_int))
                    content.append(ip)

            with open(output_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(content))

            messagebox.showinfo('成功', f'成功生成IP列表文件：{output_file}')

        except Exception as e:
            messagebox.showerror('错误', str(e))

class NetworkDialog:
    def __init__(self, parent):
        self.result = None
        self.start_ip = ''
        self.end_ip = ''
        self.single_ip = ''
        self.ip_count = 0
        self.comment = ''
        self.is_single_ip = False

        dialog = tk.Toplevel(parent)
        dialog.title('添加IP范围')
        dialog.geometry('600x450')
        dialog.transient(parent)
        dialog.grab_set()

        # 单一IP输入框架
        single_ip_frame = ttk.Frame(dialog, padding='5')
        single_ip_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(single_ip_frame, text='单一IP：').pack(side=tk.LEFT)
        self.single_ip_entry = ttk.Entry(single_ip_frame)
        self.single_ip_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 分隔线
        ttk.Separator(dialog, orient='horizontal').pack(fill=tk.X, padx=5, pady=10)

        # 起始IP输入框架
        start_ip_frame = ttk.Frame(dialog, padding='5')
        start_ip_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(start_ip_frame, text='起始IP：').pack(side=tk.LEFT)
        self.start_ip_entry = ttk.Entry(start_ip_frame)
        self.start_ip_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 结束IP输入框架
        end_ip_frame = ttk.Frame(dialog, padding='5')
        end_ip_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(end_ip_frame, text='结束IP：').pack(side=tk.LEFT)
        self.end_ip_entry = ttk.Entry(end_ip_frame)
        self.end_ip_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # IP数量输入框架
        count_frame = ttk.Frame(dialog, padding='5')
        count_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(count_frame, text='IP数量（可选）：').pack(side=tk.LEFT)
        self.count_entry = ttk.Entry(count_frame)
        self.count_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 注释输入框架
        comment_frame = ttk.Frame(dialog, padding='5')
        comment_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(comment_frame, text='注释（可选）：').pack(side=tk.LEFT)
        self.comment_entry = ttk.Entry(comment_frame)
        self.comment_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 按钮框架
        btn_frame = ttk.Frame(dialog, padding='5')
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Button(btn_frame, text='确定', command=lambda: self.ok(dialog)).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='取消', command=dialog.destroy).pack(side=tk.LEFT, padx=5)

        # 绑定输入框事件
        self.single_ip_entry.bind('<KeyRelease>', self.on_single_ip_input)
        self.start_ip_entry.bind('<KeyRelease>', self.on_range_ip_input)
        self.end_ip_entry.bind('<KeyRelease>', self.on_range_ip_input)

        dialog.wait_window()

    def validate_ip(self, ip_str):
        """验证IP地址格式"""
        try:
            if not ip_str:
                return False, '请输入IP地址'
            
            parts = ip_str.split('.')
            if len(parts) != 4:
                return False, 'IP地址必须包含4个数字段'
            
            for part in parts:
                if not part.isdigit():
                    return False, 'IP地址每个段必须是数字'
                num = int(part)
                if num < 0 or num > 255:
                    return False, 'IP地址每个段必须在0-255之间'
            
            return True, ''
        except Exception:
            return False, 'IP地址格式不正确'

    def on_single_ip_input(self, event):
        """单一IP输入事件处理"""
        if self.single_ip_entry.get().strip():
            self.start_ip_entry.config(state='disabled')
            self.end_ip_entry.config(state='disabled')
            self.count_entry.config(state='disabled')
            self.is_single_ip = True
        else:
            self.start_ip_entry.config(state='normal')
            self.end_ip_entry.config(state='normal')
            self.count_entry.config(state='normal')
            self.is_single_ip = False

    def on_range_ip_input(self, event):
        """IP范围输入事件处理"""
        if self.start_ip_entry.get().strip() or self.end_ip_entry.get().strip():
            self.single_ip_entry.config(state='disabled')
        else:
            self.single_ip_entry.config(state='normal')

    def ok(self, dialog):
        try:
            if self.is_single_ip:
                single_ip = self.single_ip_entry.get().strip()
                # 验证单一IP格式
                valid, error_msg = self.validate_ip(single_ip)
                if not valid:
                    raise ValueError(error_msg)
                
                # 设置相同的起始和结束IP
                self.start_ip = single_ip
                self.end_ip = single_ip
                self.ip_count = 1
            else:
                start_ip = self.start_ip_entry.get().strip()
                end_ip = self.end_ip_entry.get().strip()
                count_str = self.count_entry.get().strip()

                # 验证起始IP格式
                valid, error_msg = self.validate_ip(start_ip)
                if not valid:
                    raise ValueError(f'起始IP格式错误：{error_msg}')

                # 验证结束IP格式
                valid, error_msg = self.validate_ip(end_ip)
                if not valid:
                    raise ValueError(f'结束IP格式错误：{error_msg}')

                # 验证IP范围
                start_ip_obj = ipaddress.IPv4Address(start_ip)
                end_ip_obj = ipaddress.IPv4Address(end_ip)
                if start_ip_obj > end_ip_obj:
                    raise ValueError('起始IP必须小于或等于结束IP')

                # 验证IP数量
                if count_str:
                    try:
                        count = int(count_str)
                        if count <= 0:
                            raise ValueError('IP数量必须大于0')
                        max_count = int(end_ip_obj) - int(start_ip_obj) + 1
                        if count > max_count:
                            raise ValueError(f'IP数量不能大于可用范围（最大{max_count}个）')
                        self.ip_count = count
                    except ValueError as e:
                        if str(e) == 'IP数量必须大于0' or str(e).startswith('IP数量不能大于可用范围'):
                            raise
                        raise ValueError('IP数量必须是有效的整数')

                self.start_ip = start_ip
                self.end_ip = end_ip

            self.comment = self.comment_entry.get().strip()
            self.result = True
            dialog.destroy()

        except ValueError as e:
            messagebox.showerror('错误', str(e))

def main():
    root = tk.Tk()
    app = IPGeneratorGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()