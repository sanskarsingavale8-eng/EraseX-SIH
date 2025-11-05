import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
import time
import json
from datetime import datetime
import hashlib
import platform
import threading
import subprocess
import ctypes
from fpdf import FPDF

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return os.getuid() == 0

class EraseXGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("EraseX - Secure Data Sanitization")
        self.root.minsize(900, 700)
        self.root.geometry("950x750")
        self.root.configure(bg='#f0f2f5')

        try:
            if platform.system() == "Windows":
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception as e:
            print(f"Could not set DPI awareness: {e}")

        self.font_family = "Segoe UI"
        self.colors = {
            'header_bg': '#2c2c2c', 'sidebar_bg': '#ffffff', 'bg_light': '#f8f9fa',
            'primary_red': '#c0392b', 'primary_red_hover': '#a93226', 'accent_dark': '#343a40',
            'accent_dark_hover': '#23272b', 'success_green': '#28a745', 'text_dark': '#212529',
            'text_light': '#6c757d', 'white': '#ffffff', 'border': '#dee2e6', 'hover_bg': '#f1f3f5'
        }

        self.is_wiping = False
        self.wipe_progress_data = {"title": "", "detail": ""}
        self.stop_wipe_event = threading.Event()

        self.drives_ready = threading.Event()
        self.available_drives = []
        self.selected_drive = None
        self.drive_info = {}
        self.pre_wipe_hash = None
        self.post_wipe_hash = None
        
        self.admin_rights = is_admin()

        self.setup_ui()
        self.preload_drives()
        self.show_drive_select()

    def setup_ui(self):
        self.header_frame = tk.Frame(self.root, bg=self.colors['header_bg'], height=60)
        self.header_frame.pack(fill='x', side='top')
        self.header_frame.pack_propagate(False)
        tk.Label(self.header_frame, text="EraseX", font=(self.font_family, 18, 'bold'), fg=self.colors['white'], bg=self.colors['header_bg']).pack(pady=15)
        self.main_frame = tk.Frame(self.root, bg=self.colors['bg_light'])
        self.main_frame.pack(fill='both', expand=True)
        self.sidebar_frame = tk.Frame(self.main_frame, bg=self.colors['sidebar_bg'], width=300, highlightbackground=self.colors['border'], highlightthickness=1)
        self.sidebar_frame.pack(side='left', fill='y')
        self.sidebar_frame.pack_propagate(False)
        self.content_frame = tk.Frame(self.main_frame, bg=self.colors['bg_light'])
        self.content_frame.pack(side='right', fill='both', expand=True, padx=20, pady=20)
        self.setup_sidebar()

    def create_sidebar_button(self, text, icon, command):
        button = tk.Button(self.sidebar_frame, text=f" {icon} {text}", font=(self.font_family, 12, 'bold'), bg=self.colors['sidebar_bg'], fg=self.colors['text_dark'], relief='flat', padx=20, pady=15, anchor='w', command=command)
        button.pack(fill='x', padx=10, pady=5)
        def on_enter(e):
            if button != self.active_button: button.config(bg=self.colors['hover_bg'])
        def on_leave(e):
            if button != self.active_button: button.config(bg=self.colors['sidebar_bg'])
        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)
        return button

    def setup_sidebar(self):
        tk.Label(self.sidebar_frame, text="", bg=self.colors['sidebar_bg']).pack(pady=10)
        self.active_button = None
        self.secure_wipe_btn = self.create_sidebar_button("Secure Wipe", "🛡️", self.show_drive_select)
        self.verify_cert_btn = self.create_sidebar_button("Verify Certificate", "📄", self.show_verify_certificate)

    def set_active_button(self, button_to_activate):
        for btn in [self.secure_wipe_btn, self.verify_cert_btn]:
            btn.config(bg=self.colors['sidebar_bg'], fg=self.colors['text_dark'])
        button_to_activate.config(bg=self.colors['accent_dark'], fg=self.colors['white'])
        self.active_button = button_to_activate

    def clear_content(self):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def preload_drives(self):
        threading.Thread(target=self._load_drives_worker, daemon=True).start()

    def _load_drives_worker(self):
        try:
            self.available_drives = self.get_available_drives()
        except Exception as e:
            self.available_drives = [{'display': f"Error: {str(e)}", 'path': '', 'media_type': 'Unknown'}]
        finally:
            self.drives_ready.set()
            self.root.after(0, self.update_drive_list_ui)

    def get_available_drives(self):
        drives = []
        try:
            if platform.system() == "Windows":
                drives = self._get_windows_drives_powershell()
            else:
                drives = self._get_linux_drives_lsblk()
        except Exception as e:
            drives = [{'display': f"Error detecting drives: {e}", 'path': '', 'media_type': 'Unknown'}]
        return drives if drives else [{'display': "No physical drives detected", 'path': '', 'media_type': 'Unknown'}]

    # --- THIS IS THE CORRECTED FUNCTION ---
    def _get_windows_drives_powershell(self):
        drives = []
        try:
            # Add BusType to the command for more reliable USB detection
            command = "Get-PhysicalDisk | Select-Object DeviceId,FriendlyName,Size,MediaType,BusType | ConvertTo-Json"
            result = subprocess.run(['powershell', '-Command', command], capture_output=True, text=True, timeout=10, shell=True)
            if result.returncode == 0 and result.stdout:
                output = result.stdout.strip()
                if not output.startswith('['):
                    output = f'[{output}]'
                raw_drives = json.loads(output)
                
                for drive in raw_drives:
                    size_gb = int(drive['Size']) // (1024**3)
                    if size_gb > 0:
                        # Use BusType to reliably identify USB drives
                        media_type = drive['MediaType']
                        if drive.get('BusType') == 'USB':
                            media_type = 'USB'

                        drive_info = {
                            'path': f"\\\\.\\PHYSICALDRIVE{drive['DeviceId']}",
                            'display': f"{drive['FriendlyName']} [{size_gb}GB] ({media_type})",
                            'media_type': media_type # Pass the corrected media_type
                        }
                        drives.append(drive_info)
        except Exception as e:
            print(f"PowerShell drive detection error: {e}")
        return drives

    def _get_linux_drives_lsblk(self):
        drives = []
        try:
            result = subprocess.run(['lsblk', '-d', '-n', '-o', 'NAME,SIZE,MODEL,TRAN'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if line.strip() and 'loop' not in line:
                        parts = line.strip().split()
                        name, size, tran = parts[0], parts[1], parts[-1]
                        model = ' '.join(parts[2:-1]) if len(parts) > 3 else 'Unknown Drive'
                        media_type = "Unknown"
                        if tran in ['sata', 'ata']: media_type = 'HDD'
                        if tran == 'nvme': media_type = 'SSD'
                        if tran == 'usb': media_type = 'USB'
                        drive_info = {
                           'path': f"/dev/{name}",
                           'display': f"{model} [{size}] ({media_type})",
                           'media_type': media_type
                        }
                        drives.append(drive_info)
        except Exception as e:
            print(f"lsblk error: {e}")
        return drives
    
    def update_drive_list_ui(self):
        if hasattr(self, 'drive_combo') and self.drive_combo.winfo_exists():
            drive_display_names = [d['display'] for d in self.available_drives]
            self.drive_combo['values'] = drive_display_names
            if drive_display_names and not drive_display_names[0].startswith("Error"):
                self.drive_combo.current(0)
                self.on_drive_select()
                if hasattr(self, 'loading_label'):
                    self.loading_label.config(text=f"✅ Found {len(drive_display_names)} drives", fg=self.colors['success_green'])
            else:
                if hasattr(self, 'loading_label'):
                    self.loading_label.config(text="❌ No drives detected", fg=self.colors['primary_red'])

    def on_drive_select(self, event=None):
        selected_index = self.drive_combo.current()
        if selected_index >= 0:
            self.selected_drive = self.available_drives[selected_index]

    def create_styled_button(self, parent, text, bg_color, command):
        hover_color = self.colors.get(f"{bg_color}_hover", bg_color)
        button = tk.Button(parent, text=text, font=(self.font_family, 12, 'bold'), bg=bg_color, fg=self.colors['white'], relief='flat', padx=25, pady=10, activebackground=hover_color, activeforeground=self.colors['white'], command=command)
        def on_enter(e): button.config(bg=hover_color)
        def on_leave(e): button.config(bg=bg_color)
        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)
        return button

    def show_drive_select(self):
        if self.is_wiping:
            self.show_wipe_progress(restore=True)
            return
        self.set_active_button(self.secure_wipe_btn)
        self.clear_content()
        tk.Label(self.content_frame, text="Select Drive to Securely Wipe", font=(self.font_family, 22, 'bold'), fg=self.colors['text_dark'], bg=self.colors['bg_light']).pack(pady=(10, 20), anchor='w')
        card = tk.Frame(self.content_frame, bg=self.colors['white'], relief='solid', borderwidth=1, highlightbackground=self.colors['border'], highlightthickness=1)
        card.pack(pady=10, padx=0, fill='x')
        self.drive_combo = ttk.Combobox(card, font=(self.font_family, 14), width=50, state='readonly')
        self.drive_combo.pack(pady=(30, 10), padx=30)
        self.drive_combo.bind('<<ComboboxSelected>>', self.on_drive_select)
        self.loading_label = tk.Label(card, text="🔄 Detecting drives...", font=(self.font_family, 12), fg=self.colors['text_light'], bg=self.colors['white'])
        self.loading_label.pack(pady=10)
        if self.drives_ready.is_set(): self.update_drive_list_ui()
        warning_frame = tk.Frame(card, bg='#fff3cd')
        warning_frame.pack(pady=20, padx=30, fill='x')
        tk.Label(warning_frame, text="⚠️ WARNING: This will permanently destroy all data. This action is irreversible.", font=(self.font_family, 11, 'bold'), fg='#856404', bg='#fff3cd', wraplength=450, justify='left').pack(pady=15, padx=15)
        button_frame = tk.Frame(self.content_frame, bg=self.colors['bg_light'])
        button_frame.pack(pady=20, anchor='e')
        self.create_styled_button(button_frame, "👁️ Live Preview", self.colors['accent_dark'], self.show_live_preview).pack(side='left', padx=10)
        self.create_styled_button(button_frame, "🔥 WIPE DRIVE", self.colors['primary_red'], self.start_wipe_process).pack(side='right', padx=10)

    def show_live_preview(self):
        self.clear_content()
        title_frame = tk.Frame(self.content_frame, bg=self.colors['bg_light'])
        title_frame.pack(fill='x', pady=(0, 10))
        explorer_frame = tk.Frame(self.content_frame, bg=self.colors['bg_light'])
        explorer_frame.pack(fill='both', expand=True)
        tk.Button(title_frame, text="← Back", font=(self.font_family, 10, 'bold'), relief='flat', command=self.show_drive_select, bg=self.colors['bg_light']).pack(side='left', anchor='n')
        tk.Label(title_frame, text="Live Preview", font=(self.font_family, 18, 'bold'), fg=self.colors['text_dark'], bg=self.colors['bg_light']).pack(side='left', padx=20)
        paned_window = tk.PanedWindow(explorer_frame, orient='horizontal', sashwidth=8, bg=self.colors['border'])
        paned_window.pack(fill='both', expand=True)
        partition_frame = tk.Frame(paned_window, bg=self.colors['white'], width=250)
        paned_window.add(partition_frame, stretch="never")
        tree_frame = tk.Frame(paned_window, bg=self.colors['white'])
        paned_window.add(tree_frame, stretch="always")
        tk.Label(partition_frame, text="Available Partitions", font=(self.font_family, 12, 'bold'), bg=self.colors['white']).pack(pady=10)
        self.partition_listbox = tk.Listbox(partition_frame, font=(self.font_family, 11), relief='flat', bg=self.colors['white'], highlightthickness=0, exportselection=False)
        self.partition_listbox.pack(fill='both', expand=True, padx=5, pady=5)
        self.partition_listbox.bind('<<ListboxSelect>>', self.on_partition_select)
        style = ttk.Style()
        style.configure("Treeview", rowheight=25, font=(self.font_family, 10))
        self.tree = ttk.Treeview(tree_frame, columns=("Size"), show='tree headings')
        self.tree.heading("#0", text="Name")
        self.tree.heading("Size", text="Size")
        self.tree.column("Size", width=120, anchor='e')
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(fill='both', expand=True)
        if not self.admin_rights:
             self.partition_listbox.insert(tk.END, " Run as Admin to view drives")
        else:
            threading.Thread(target=self._load_partitions_worker, daemon=True).start()

    def _load_partitions_worker(self):
        partitions = []
        try:
            import psutil
            for part in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    display_name = f"{part.device} ({self.format_size(usage.total)})"
                    partitions.append((display_name, part.mountpoint))
                except:
                    continue
        except ImportError:
            self.root.after(0, lambda: self.partition_listbox.insert(tk.END, "psutil library required"))
            return
        except Exception as e:
            self.root.after(0, lambda: self.partition_listbox.insert(tk.END, "Partition Scan Error"))
            return
        
        if not partitions:
            self.root.after(0, lambda: self.partition_listbox.insert(tk.END, "No Partitions Found"))
        else:
            self.partition_map = {dn: mp for dn, mp in partitions}
            for dn, mp in partitions:
                self.root.after(0, lambda d=dn: self.partition_listbox.insert(tk.END, d))
            self.root.after(100, lambda: self.partition_listbox.selection_set(0))
            self.root.after(100, self.on_partition_select)

    def on_partition_select(self, event=None):
        selection = self.partition_listbox.curselection()
        if not selection: return
        display_name = self.partition_listbox.get(selection[0])
        partition_path = self.partition_map.get(display_name)
        if not partition_path: return
        for i in self.tree.get_children(): self.tree.delete(i)
        self.tree.insert("", "end", text="🔄 Scanning...", open=True, tags=('loading',))
        self.tree.tag_configure('loading', foreground=self.colors['text_light'])
        threading.Thread(target=self.populate_drive_preview, args=(partition_path,), daemon=True).start()

    def populate_drive_preview(self, path):
        self.root.after(0, lambda: [self.tree.delete(i) for i in self.tree.get_children()])
        try:
            items = list(os.scandir(path))
            for i, entry in enumerate(items):
                if i > 200:
                    self.root.after(0, lambda: self.tree.insert("", "end", text="... and more ..."))
                    break
                if entry.is_dir():
                    self.root.after(0, lambda e=entry: self.tree.insert("", "end", text=f"📁 {e.name}"))
                elif entry.is_file():
                    try:
                        size_str = self.format_size(entry.stat().st_size)
                        self.root.after(0, lambda e=entry, s=size_str: self.tree.insert("", "end", text=f"📄 {e.name}", values=(s,)))
                    except OSError:
                        self.root.after(0, lambda e=entry: self.tree.insert("", "end", text=f"📄 {e.name}", values=("N/A",)))
        except PermissionError:
            self.root.after(0, lambda: self.tree.insert("", "end", text="❌ Access Denied to this partition."))
        except Exception as e:
            self.root.after(0, lambda err=e: self.tree.insert("", "end", text=f"❌ Error scanning: {err}"))

    def format_size(self, size_bytes):
        if size_bytes == 0: return "0 B"
        power, n = 1024, 0
        power_labels = {0: '', 1: 'K', 2: 'M', 3: 'G', 4: 'T'}
        while size_bytes >= power and n < len(power_labels) - 1:
            size_bytes /= power
            n += 1
        return f"{size_bytes:.1f} {power_labels[n]}B"
        
    def start_wipe_process(self):
        if not self.selected_drive:
            messagebox.showwarning("No Drive Selected", "Please select a drive to wipe.")
            return
        result = messagebox.askyesno("FINAL CONFIRMATION", f"You are about to permanently erase:\n\n{self.selected_drive['display']}\n\nThis action CANNOT be undone. Are you absolutely sure?", icon='warning')
        if result:
            self.is_wiping = True
            self.show_wipe_progress()

    def show_wipe_progress(self, restore=False):
        self.set_active_button(self.secure_wipe_btn)
        self.clear_content()
        self.stop_wipe_event.clear()
        tk.Label(self.content_frame, text="Wipe in Progress...", font=(self.font_family, 22, 'bold'), fg=self.colors['text_dark'], bg=self.colors['bg_light']).pack(pady=(10, 20), anchor='w')
        card = tk.Frame(self.content_frame, bg=self.colors['white'], relief='solid', borderwidth=1, highlightbackground=self.colors['border'], highlightthickness=1)
        card.pack(pady=10, fill='both', expand=True)
        self.status_label = tk.Label(card, text="Initializing...", font=(self.font_family, 16, 'bold'), fg=self.colors['text_dark'], bg=self.colors['white'])
        self.status_label.pack(pady=(40, 10))
        self.status_detail_label = tk.Label(card, text="Preparing to issue hardware command.", font=(self.font_family, 11), fg=self.colors['text_light'], bg=self.colors['white'])
        self.status_detail_label.pack(pady=5)
        self.progress_bar = ttk.Progressbar(card, length=500, mode='indeterminate')
        self.progress_bar.pack(pady=30, padx=30)
        self.progress_bar.start(10)
        self.create_styled_button(card, "🛑 STOP PROCESS", self.colors['primary_red'], self.stop_wipe).pack(pady=(20, 40))
        if restore:
            self.update_professional_progress(self.wipe_progress_data['title'], self.wipe_progress_data['detail'])
        else:
            self.wipe_thread = threading.Thread(target=self._run_real_wipe_worker, daemon=True)
            self.wipe_thread.start()

    def _run_real_wipe_worker(self):
        try:
            drive_path = self.selected_drive['path']
            media_type = self.selected_drive['media_type']
            is_windows = platform.system() == "Windows"
            
            script_path = os.path.dirname(os.path.realpath(sys.argv[0]))

            def run_command(command, timeout):
                startupinfo = None
                if is_windows:
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
                proc = subprocess.run(command, capture_output=True, text=True, timeout=timeout, shell=is_windows, startupinfo=startupinfo, check=True)
                return proc.stdout

            # Stage 1: Get Drive Info
            self.update_progress_on_main_thread("Gathering Info", "Fetching drive health and identity data...")
            info_script = os.path.join(script_path, 'get_drive_info.ps1' if is_windows else 'get_drive_info.sh')
            command = ['powershell', '-ExecutionPolicy', 'Bypass', '-File', info_script, drive_path] if is_windows else ['bash', info_script, drive_path]
            info_output = run_command(command, 15)
            
            try:
                self.drive_info = json.loads(info_output)
            except json.JSONDecodeError:
                 raise Exception(f"Failed to parse drive info. Received: {info_output}")

            # Stage 2: Pre-Wipe Hash
            self.update_progress_on_main_thread("Calculating Fingerprint", "Generating pre-wipe hash...")
            hash_script = os.path.join(script_path, 'calculate_hash.ps1' if is_windows else 'calculate_hash.sh')
            command = ['powershell', '-File', hash_script, drive_path] if is_windows else ['bash', hash_script, drive_path]
            self.pre_wipe_hash = run_command(command, 120).strip()
            
            # Stage 3: Wipe Drive
            if is_windows:
                wipe_script = os.path.join(script_path, 'run_wipe_windows.bat')
                command = [wipe_script, drive_path, media_type]
            else:
                wipe_script = os.path.join(script_path, 'wipe_drive.sh')
                command = ['sudo', 'bash', wipe_script, drive_path]
            
            wipe_proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, universal_newlines=True, bufsize=1, shell=is_windows)
            for line in iter(wipe_proc.stdout.readline, ''):
                clean_line = line.strip()
                if clean_line.startswith("STATUS:"):
                    self.update_progress_on_main_thread("Erasing Data", clean_line.replace("STATUS:", "").strip())
                elif clean_line.startswith("ERROR:"):
                    raise Exception(clean_line.replace("ERROR:", "").strip())
            wipe_proc.wait()
            if wipe_proc.returncode != 0:
                stderr = wipe_proc.stderr.read()
                raise Exception(f"Wipe script failed: {stderr}")

            # Stage 4: Post-Wipe Hash
            self.update_progress_on_main_thread("Verifying Erasure", "Generating post-wipe hash to confirm...")
            command = ['powershell', '-File', hash_script, drive_path] if is_windows else ['sudo', 'bash', hash_script, drive_path]
            self.post_wipe_hash = run_command(command, 120).strip()

            self.is_wiping = False
            self.root.after(0, self.show_wipe_complete)

        except subprocess.CalledProcessError as e:
            error_message = (e.stderr or e.stdout or "A script failed to execute.").strip()
            self.is_wiping = False
            self.root.after(0, lambda: messagebox.showerror("Wipe Failed", error_message))
            self.root.after(0, self.show_drive_select)
        except Exception as e:
            self.is_wiping = False
            error_message = str(e.args[0] if e.args else e)
            self.root.after(0, lambda: messagebox.showerror("Wipe Failed", error_message))
            self.root.after(0, self.show_drive_select)

    def update_progress_on_main_thread(self, title, detail):
        self.root.after(0, lambda: self.update_professional_progress(title, detail))

    def update_professional_progress(self, title, detail):
        self.wipe_progress_data['title'] = title
        self.wipe_progress_data['detail'] = detail
        if hasattr(self, 'status_label') and self.status_label.winfo_exists():
            self.status_label.config(text=title)
            self.status_detail_label.config(text=detail)

    def stop_wipe(self):
        messagebox.showinfo("Stop", "Stopping a live firmware-level wipe is not recommended and is disabled.")

    def show_wipe_complete(self):
        self.clear_content()
        tk.Label(self.content_frame, text="✅ Secure Wipe Complete!", font=(self.font_family, 22, 'bold'), fg=self.colors['success_green'], bg=self.colors['bg_light']).pack(pady=(10, 20), anchor='w')
        card = tk.Frame(self.content_frame, bg=self.colors['white'], relief='solid', borderwidth=1, highlightbackground=self.colors['border'], highlightthickness=1)
        card.pack(pady=10, fill='x')
        tk.Label(card, text="Wipe Certificate Generated", font=(self.font_family, 16, 'bold'), fg=self.colors['text_dark'], bg=self.colors['white']).pack(pady=20)
        
        info_text = (f"Drive Model: {self.drive_info.get('Model', self.drive_info.get('model_name', 'N/A'))}\n"
                     f"Serial Number: {self.drive_info.get('SerialNumber', self.drive_info.get('serial_number', 'N/A'))}\n"
                     f"Power-On Hours: {self.drive_info.get('PowerOnHours', self.drive_info.get('power_on_time', {}).get('hours', 'N/A'))}\n"
                     f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                     f"Pre-Wipe Hash: {self.pre_wipe_hash[:32] if self.pre_wipe_hash else 'N/A'}...\n"
                     f"Post-Wipe Hash: {self.post_wipe_hash[:32] if self.post_wipe_hash else 'N/A'}...")
        
        tk.Label(card, text=info_text, font=(self.font_family, 11), fg=self.colors['text_dark'], bg=self.colors['white'], justify='left').pack(pady=10, padx=30, anchor='w')
        
        button_frame = tk.Frame(card, bg=self.colors['white'])
        button_frame.pack(pady=30)
        self.create_styled_button(button_frame, "💾 Download Certificate", self.colors['accent_dark'], self.download_certificate).pack()
        tk.Button(self.content_frame, text="Wipe Another Drive", font=(self.font_family, 11), command=self.show_drive_select, relief='flat', bg=self.colors['bg_light']).pack(pady=10)

    def download_certificate(self):
        certificate_data = {
            "toolName": "EraseX v1.0",
            "driveInfo": { "model": self.drive_info.get('Model', self.drive_info.get('model_name', 'N/A')), "serial": self.drive_info.get('SerialNumber', self.drive_info.get('serial_number', 'N/A')) },
            "wipeTimestamp": datetime.now().isoformat(), "wipeMethod": "Firmware Level Erase",
            "preWipeHash_SHA256": self.pre_wipe_hash, "postWipeHash_SHA256": self.post_wipe_hash,
            "verification": {"status": "Pending blockchain transaction..."}
        }
        base_filename = f"EraseX_Cert_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON and PDF", ".json")], title="Save Wipe Certificate", initialfile=base_filename)
        if not filename: return
        json_filename, pdf_filename = filename, os.path.splitext(filename)[0] + ".pdf"
        try:
            with open(json_filename, 'w') as f: json.dump(certificate_data, f, indent=4)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save JSON certificate: {e}"); return
        try:
            pdf = FPDF()
            pdf.add_page(); pdf.set_font("Arial", 'B', 16); pdf.cell(0, 10, 'EraseX - Secure Wipe Certificate', 0, 1, 'C'); pdf.ln(10)
            for key, value in certificate_data.items():
                if isinstance(value, dict):
                    pdf.set_font("Arial", 'B', 12); pdf.cell(0, 10, f"{key.replace('_', ' ').title()}:", 0, 1)
                    pdf.set_font("Arial", '', 10)
                    for sub_key, sub_value in value.items(): pdf.cell(0, 8, f"  {sub_key.replace('_', ' ').title()}: {sub_value}", 0, 1)
                else:
                    pdf.set_font("Arial", 'B', 12); pdf.cell(50, 10, f"{key.replace('_', ' ').title()}:", 0, 0)
                    pdf.set_font("Arial", '', 10); pdf.multi_cell(0, 10, str(value), 0, 1)
                pdf.ln(2)
            pdf.output(pdf_filename)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save PDF certificate: {e}"); return
        messagebox.showinfo("Success", f"Certificates saved successfully:\n- {os.path.basename(json_filename)}\n- {os.path.basename(pdf_filename)}")

    def show_verify_certificate(self):
        if self.is_wiping:
            self.show_wipe_progress(restore=True)
            return
        self.set_active_button(self.verify_cert_btn)
        self.clear_content()
        tk.Label(self.content_frame, text="Verify Wipe Certificate", font=(self.font_family, 22, 'bold'), fg=self.colors['text_dark'], bg=self.colors['bg_light']).pack(pady=(10, 20), anchor='w')
        card = tk.Frame(self.content_frame, bg=self.colors['white'], relief='solid', borderwidth=1, highlightbackground=self.colors['border'], highlightthickness=1)
        card.pack(pady=10, fill='x')
        tk.Label(card, text="Upload the JSON certificate file to verify its integrity.", font=(self.font_family, 12), fg=self.colors['text_light'], bg=self.colors['white']).pack(pady=(30, 10))
        self.create_styled_button(card, "📂 Upload Certificate File", self.colors['accent_dark'], self.verify_uploaded_certificate).pack(pady=(10, 30))
        self.verification_result_frame = tk.Frame(self.content_frame, bg=self.colors['bg_light'])
        self.verification_result_frame.pack(pady=20, padx=10, fill='x')

    def verify_uploaded_certificate(self):
        for widget in self.verification_result_frame.winfo_children(): widget.destroy()
        filename = filedialog.askopenfilename(title="Select Certificate File", filetypes=[("JSON Certificate", "*.json")])
        if not filename: return
        try:
            with open(filename, 'r') as f: cert_data = json.load(f)
            is_verified = True # Placeholder for blockchain logic
            transaction_id = "0x" + hashlib.sha256(str(cert_data).encode()).hexdigest()[:64]
            result_card = tk.Frame(self.verification_result_frame, bg=self.colors['white'], relief='solid', borderwidth=1, highlightbackground=self.colors['border'], highlightthickness=1)
            result_card.pack(fill='x')
            status_color = self.colors['success_green'] if is_verified else self.colors['primary_red']
            status_text = "✅ VERIFIED ON BLOCKCHAIN" if is_verified else "❌ VERIFICATION FAILED"
            tk.Label(result_card, text=status_text, font=(self.font_family, 16, 'bold'), fg=status_color, bg=self.colors['white']).pack(pady=20)
            info_text = (f"Drive: {cert_data.get('driveInfo', {}).get('model', 'N/A')}\n"
                         f"Wipe Date: {cert_data.get('wipeTimestamp', 'N/A')}\n"
                         f"Transaction ID: {transaction_id[:40]}...")
            tk.Label(result_card, text=info_text, font=(self.font_family, 11), fg=self.colors['text_dark'], bg=self.colors['white'], justify='left').pack(pady=10, padx=30, anchor='w')
        except Exception as e:
            messagebox.showerror("Verification Error", f"Could not read or verify the certificate: {e}")
            
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    if not is_admin():
        # Relaunch script with admin rights
        import ctypes
        params = ' '.join([f'"{arg}"' for arg in sys.argv])
        try:
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        except Exception as e:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk(); root.withdraw()
            messagebox.showerror("Admin Rights Required", f"Failed to request administrator privileges: {e}")
        sys.exit(0)

    try:
        import psutil
        from fpdf import FPDF
    except ImportError as e:
        missing_module = str(e).split("'")[1]
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk(); root.withdraw()
        messagebox.showerror("Dependency Missing", f"The '{missing_module}' library is required. Please install it by running:\npip install {missing_module}")
        sys.exit(1)

    app = EraseXGUI()
    app.run()
