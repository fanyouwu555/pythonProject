import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import threading
import os
import sys


class RobocopyGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Robocopy GUI Tool")
        self.root.geometry("800x700")

        # 设置样式
        self.style = ttk.Style()
        self.style.configure('TFrame', background='#f0f0f0')
        self.style.configure('TLabel', background='#f0f0f0', font=('Arial', 10))
        self.style.configure('TButton', font=('Arial', 10))
        self.style.configure('TCheckbutton', background='#f0f0f0', font=('Arial', 9))

        self.create_widgets()

    def create_widgets(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 源目录选择
        ttk.Label(main_frame, text="源目录:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.source_var = tk.StringVar()
        source_entry = ttk.Entry(main_frame, textvariable=self.source_var, width=60)
        source_entry.grid(row=0, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        ttk.Button(main_frame, text="浏览", command=self.browse_source).grid(row=0, column=3, pady=5, padx=5)

        # 目标目录选择
        ttk.Label(main_frame, text="目标目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.dest_var = tk.StringVar()
        dest_entry = ttk.Entry(main_frame, textvariable=self.dest_var, width=60)
        dest_entry.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        ttk.Button(main_frame, text="浏览", command=self.browse_dest).grid(row=1, column=3, pady=5, padx=5)

        # 文件筛选
        ttk.Label(main_frame, text="文件筛选:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.file_filter_var = tk.StringVar(value="*.*")
        ttk.Entry(main_frame, textvariable=self.file_filter_var, width=60).grid(row=2, column=1, columnspan=3,
                                                                                sticky=(tk.W, tk.E), pady=5,
                                                                                padx=(5, 0))

        # 复制选项框架
        options_frame = ttk.LabelFrame(main_frame, text="复制选项", padding="5")
        options_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)

        # 第一列选项
        self.subdirs_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="复制子目录 (/S)", variable=self.subdirs_var).grid(row=0, column=0,
                                                                                               sticky=tk.W)

        self.empty_subdirs_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="包括空子目录 (/E)", variable=self.empty_subdirs_var).grid(row=1, column=0,
                                                                                                       sticky=tk.W)

        self.mirror_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="镜像同步 (/MIR) - 危险!", variable=self.mirror_var).grid(row=2, column=0,
                                                                                                      sticky=tk.W)

        self.purge_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="删除目标多余文件 (/PURGE)", variable=self.purge_var).grid(row=3, column=0,
                                                                                                       sticky=tk.W)

        # 第二列选项
        self.copy_all_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="复制所有属性 (/COPYALL)", variable=self.copy_all_var).grid(row=0, column=1,
                                                                                                        sticky=tk.W,
                                                                                                        padx=(20, 0))

        self.restart_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="断点续传 (/Z)", variable=self.restart_var).grid(row=1, column=1,
                                                                                             sticky=tk.W, padx=(20, 0))

        self.multi_thread_var = tk.BooleanVar()
        self.mt_threads_var = tk.StringVar(value="8")
        mt_frame = ttk.Frame(options_frame)
        mt_frame.grid(row=2, column=1, sticky=tk.W, padx=(20, 0))
        ttk.Checkbutton(mt_frame, text="多线程 (/MT:", variable=self.multi_thread_var).grid(row=0, column=0,
                                                                                            sticky=tk.W)
        ttk.Entry(mt_frame, textvariable=self.mt_threads_var, width=3).grid(row=0, column=1, padx=2)
        ttk.Label(mt_frame, text=")").grid(row=0, column=2, sticky=tk.W)

        self.move_files_var = tk.BooleanVar()
        ttk.Checkbutton(options_frame, text="移动文件 (/MOV)", variable=self.move_files_var).grid(row=3, column=1,
                                                                                                  sticky=tk.W,
                                                                                                  padx=(20, 0))

        # 第三列选项
        self.retry_var = tk.BooleanVar()
        self.retry_count_var = tk.StringVar(value="3")
        retry_frame = ttk.Frame(options_frame)
        retry_frame.grid(row=0, column=2, sticky=tk.W, padx=(20, 0))
        ttk.Checkbutton(retry_frame, text="重试次数 (/R:", variable=self.retry_var).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(retry_frame, textvariable=self.retry_count_var, width=3).grid(row=0, column=1, padx=2)
        ttk.Label(retry_frame, text=")").grid(row=0, column=2, sticky=tk.W)

        self.wait_var = tk.BooleanVar()
        self.wait_time_var = tk.StringVar(value="10")
        wait_frame = ttk.Frame(options_frame)
        wait_frame.grid(row=1, column=2, sticky=tk.W, padx=(20, 0))
        ttk.Checkbutton(wait_frame, text="等待时间 (/W:", variable=self.wait_var).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(wait_frame, textvariable=self.wait_time_var, width=3).grid(row=0, column=1, padx=2)
        ttk.Label(wait_frame, text="秒)").grid(row=0, column=2, sticky=tk.W)

        # 排除选项
        exclude_frame = ttk.LabelFrame(main_frame, text="排除选项", padding="5")
        exclude_frame.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)

        ttk.Label(exclude_frame, text="排除文件:").grid(row=0, column=0, sticky=tk.W)
        self.exclude_files_var = tk.StringVar()
        ttk.Entry(exclude_frame, textvariable=self.exclude_files_var, width=40).grid(row=0, column=1,
                                                                                     sticky=(tk.W, tk.E), padx=5)

        ttk.Label(exclude_frame, text="排除目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.exclude_dirs_var = tk.StringVar()
        ttk.Entry(exclude_frame, textvariable=self.exclude_dirs_var, width=40).grid(row=1, column=1,
                                                                                    sticky=(tk.W, tk.E), padx=5, pady=5)

        # 日志选项
        log_frame = ttk.LabelFrame(main_frame, text="日志选项", padding="5")
        log_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)

        self.log_var = tk.BooleanVar(value=True)
        self.log_file_var = tk.StringVar()
        ttk.Checkbutton(log_frame, text="生成日志文件", variable=self.log_var).grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(log_frame, textvariable=self.log_file_var, width=40).grid(row=0, column=1, sticky=(tk.W, tk.E),
                                                                            padx=5)
        ttk.Button(log_frame, text="浏览", command=self.browse_log_file).grid(row=0, column=2, padx=5)

        self.verbose_var = tk.BooleanVar()
        ttk.Checkbutton(log_frame, text="详细输出 (/V)", variable=self.verbose_var).grid(row=1, column=0, sticky=tk.W,
                                                                                         pady=5)

        self.list_only_var = tk.BooleanVar()
        ttk.Checkbutton(log_frame, text="仅列出不执行 (/L)", variable=self.list_only_var).grid(row=1, column=1,
                                                                                               sticky=tk.W, pady=5)

        # 命令预览
        ttk.Label(main_frame, text="命令预览:").grid(row=6, column=0, sticky=tk.W, pady=(10, 0))
        self.command_preview = scrolledtext.ScrolledText(main_frame, height=3, width=80)
        self.command_preview.grid(row=7, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)

        # 输出窗口
        ttk.Label(main_frame, text="执行输出:").grid(row=8, column=0, sticky=tk.W, pady=(10, 0))
        self.output_text = scrolledtext.ScrolledText(main_frame, height=15, width=80)
        self.output_text.grid(row=9, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=10, column=0, columnspan=4, pady=10)

        ttk.Button(button_frame, text="生成命令", command=self.generate_command).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="执行命令", command=self.execute_command).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清除输出", command=self.clear_output).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="退出", command=self.root.quit).pack(side=tk.LEFT, padx=5)

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(9, weight=1)

        # 绑定事件
        self.mirror_var.trace('w', self.on_mirror_change)
        self.empty_subdirs_var.trace('w', self.on_empty_subdirs_change)
        self.subdirs_var.trace('w', self.on_subdirs_change)

    def browse_source(self):
        directory = filedialog.askdirectory()
        if directory:
            self.source_var.set(directory)
            self.generate_command()

    def browse_dest(self):
        directory = filedialog.askdirectory()
        if directory:
            self.dest_var.set(directory)
            self.generate_command()

    def browse_log_file(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("All files", "*.*")]
        )
        if filename:
            self.log_file_var.set(filename)

    def on_mirror_change(self, *args):
        if self.mirror_var.get():
            self.subdirs_var.set(False)
            self.empty_subdirs_var.set(False)
            self.purge_var.set(False)

    def on_empty_subdirs_change(self, *args):
        if self.empty_subdirs_var.get():
            self.subdirs_var.set(False)
            self.mirror_var.set(False)

    def on_subdirs_change(self, *args):
        if self.subdirs_var.get():
            self.empty_subdirs_var.set(False)
            self.mirror_var.set(False)

    def generate_command(self):
        source = self.source_var.get().strip()
        dest = self.dest_var.get().strip()
        file_filter = self.file_filter_var.get().strip()

        if not source or not dest:
            self.command_preview.delete(1.0, tk.END)
            self.command_preview.insert(tk.END, "请先选择源目录和目标目录")
            return

        command = ["robocopy", f'"{source}"', f'"{dest}"']

        if file_filter and file_filter != "*.*":
            command.append(f'"{file_filter}"')

        # 复制选项
        if self.mirror_var.get():
            command.append("/MIR")
        elif self.empty_subdirs_var.get():
            command.append("/E")
        elif self.subdirs_var.get():
            command.append("/S")

        if self.copy_all_var.get():
            command.append("/COPYALL")

        if self.restart_var.get():
            command.append("/Z")

        if self.multi_thread_var.get():
            threads = self.mt_threads_var.get().strip()
            if threads.isdigit():
                command.append(f"/MT:{threads}")

        if self.move_files_var.get():
            command.append("/MOV")

        if self.purge_var.get() and not self.mirror_var.get():
            command.append("/PURGE")

        # 重试选项
        if self.retry_var.get():
            retry_count = self.retry_count_var.get().strip()
            if retry_count.isdigit():
                command.append(f"/R:{retry_count}")

        if self.wait_var.get():
            wait_time = self.wait_time_var.get().strip()
            if wait_time.isdigit():
                command.append(f"/W:{wait_time}")

        # 排除选项
        exclude_files = self.exclude_files_var.get().strip()
        if exclude_files:
            command.append(f"/XF {exclude_files}")

        exclude_dirs = self.exclude_dirs_var.get().strip()
        if exclude_dirs:
            command.append(f"/XD {exclude_dirs}")

        # 日志选项
        if self.list_only_var.get():
            command.append("/L")

        if self.verbose_var.get():
            command.append("/V")

        if self.log_var.get() and self.log_file_var.get():
            log_file = self.log_file_var.get().strip()
            if log_file:
                command.append(f"/LOG:\"{log_file}\"")

        command_str = " ".join(command)

        self.command_preview.delete(1.0, tk.END)
        self.command_preview.insert(tk.END, command_str)

    def execute_command(self):
        command = self.command_preview.get(1.0, tk.END).strip()

        if not command or command.startswith("请先选择"):
            messagebox.showwarning("警告", "请先生成有效的命令")
            return

        if self.list_only_var.get():
            if not messagebox.askyesno("确认", "这是预览模式 (/L)，不会实际执行文件操作。继续吗？"):
                return

        if self.mirror_var.get() or self.purge_var.get():
            if not messagebox.askyesno("危险操作", "此操作会删除目标目录中的文件！\n\n确定要继续吗？"):
                return

        # 在新线程中执行命令
        thread = threading.Thread(target=self.run_command, args=(command,))
        thread.daemon = True
        thread.start()

    def run_command(self, command):
        self.output_text.insert(tk.END, f"执行命令: {command}\n")
        self.output_text.insert(tk.END, "=" * 50 + "\n")
        self.output_text.see(tk.END)

        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )

            for line in process.stdout:
                self.output_text.insert(tk.END, line)
                self.output_text.see(tk.END)
                self.root.update()

            process.wait()

            # 添加执行结果
            self.output_text.insert(tk.END, "\n" + "=" * 50 + "\n")
            self.output_text.insert(tk.END, f"命令执行完成，退出代码: {process.returncode}\n")

            # 解释退出代码
            exit_codes = {
                0: "复制成功，没有文件需要复制（所有文件都是最新的）",
                1: "复制成功，复制了一些文件",
                2: "检测到目标目录中存在一些源目录中不存在的额外文件",
                3: "复制了一些文件，并且目标中有额外文件 (1+2)",
                4: "检测到不匹配的文件（某些文件在源和目标中存在，但无法复制）",
                5: "复制了一些文件，并且有不匹配的文件 (1+4)",
                6: "目标中有额外文件，并且有不匹配的文件 (2+4)",
                7: "复制了一些文件，目标中有额外文件，并且有不匹配的文件 (1+2+4)",
                8: "操作期间发生了错误，至少有一个文件无法复制",
                16: "严重错误，Robocopy 没有做任何事"
            }

            if process.returncode in exit_codes:
                self.output_text.insert(tk.END, f"含义: {exit_codes[process.returncode]}\n")

            self.output_text.see(tk.END)

        except Exception as e:
            self.output_text.insert(tk.END, f"\n错误: {str(e)}\n")
            self.output_text.see(tk.END)

    def clear_output(self):
        self.output_text.delete(1.0, tk.END)


def main():
    root = tk.Tk()
    app = RobocopyGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()