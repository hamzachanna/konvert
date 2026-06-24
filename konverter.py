import os
import sys
import subprocess
import shutil
import re
import threading
import time

def use_pillow(inp, out, progress_callback=None, status_callback=None):
    if status_callback:
        status_callback("Opening image...")
    if progress_callback:
        progress_callback(10)
    
    try:
        from PIL import Image
    except ImportError:
        if status_callback:
            status_callback("Pillow library not found. Installing Pillow...")
        try:
            subprocess.run([sys.executable, '-m', 'pip', 'install', 'Pillow'], check=True)
            from PIL import Image
        except Exception as e:
            raise RuntimeError(f"Failed to install Pillow: {e}. Please run: pip install Pillow")
            
    try:
        img = Image.open(inp)
        if progress_callback:
            progress_callback(40)
            
        ext_out = os.path.splitext(out)[1].lstrip('.').lower()
        # Handle transparency when converting to JPEG which doesn't support alpha channel
        if ext_out in ['jpg', 'jpeg']:
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                if status_callback:
                    status_callback("Converting RGBA to RGB for JPEG...")
                img = img.convert('RGB')
        
        if progress_callback:
            progress_callback(70)
            
        img.save(out)
        if progress_callback:
            progress_callback(100)
        if status_callback:
            status_callback("Image conversion successful!")
    except Exception as e:
        raise RuntimeError(f"Error during image conversion: {e}")

def use_ffmpeg(inp, out, progress_callback=None, status_callback=None):
    if status_callback:
        status_callback("Starting video conversion using FFmpeg...")
    if progress_callback:
        progress_callback(0)
        
    cmd = ['ffmpeg', '-y', '-i', inp, out]
    
    # Check if ffmpeg exists in the PATH
    try:
        subprocess.run(['ffmpeg', '-version'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        raise RuntimeError("FFmpeg (ffmpeg) is not installed or not in the PATH. Video conversion requires FFmpeg.")
        
    try:
        duration_regex = re.compile(r"Duration:\s*(\d{2}:\d{2}:\d{2}\.\d+)")
        time_regex = re.compile(r"time=(\d{2}:\d{2}:\d{2}\.\d+)")
        
        def get_seconds(time_str):
            parts = time_str.strip().split(':')
            if len(parts) == 3:
                h, m, s = parts
                return float(h) * 3600 + float(m) * 60 + float(s)
            return 0.0
            
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        total_duration = None
        
        # FFmpeg outputs status details to stderr
        while True:
            line = process.stderr.readline()
            if not line:
                break
            
            # Parse total duration to scale progress percentage
            if total_duration is None:
                match = duration_regex.search(line)
                if match:
                    total_duration = get_seconds(match.group(1))
                    if status_callback:
                        status_callback(f"Converting video... Total Duration: {match.group(1)}")
            
            # Parse current time
            match = time_regex.search(line)
            if match and total_duration:
                current_time = get_seconds(match.group(1))
                percent = min(99, int((current_time / total_duration) * 100))
                if progress_callback:
                    progress_callback(percent)
                if status_callback:
                    status_callback(f"Converting video... {percent}% complete ({match.group(1)} processed)")
                    
        process.wait()
        if process.returncode != 0:
            raise subprocess.CalledProcessError(process.returncode, cmd)
            
        if progress_callback:
            progress_callback(100)
        if status_callback:
            status_callback("Video conversion successful!")
            
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Error running FFmpeg (exit code {e.returncode})")
    except Exception as e:
        raise RuntimeError(f"Error during video conversion: {e}")

def use_libreoffice(inp, out, progress_callback=None, status_callback=None):
    ext_out = os.path.splitext(out)[1].lstrip('.').lower()
    if status_callback:
        status_callback(f"Converting document to {ext_out.upper()} using LibreOffice...")
    if progress_callback:
        progress_callback(10)
        
    outdir = os.path.dirname(os.path.abspath(out)) or '.'
    inp_basename = os.path.basename(inp)
    inp_name_without_ext = os.path.splitext(inp_basename)[0]
    expected_output_name = inp_name_without_ext + '.' + ext_out
    expected_output_path = os.path.join(outdir, expected_output_name)
    
    if os.path.exists(expected_output_path):
        try:
            os.remove(expected_output_path)
        except Exception:
            pass
            
    # Locate LibreOffice
    soffice_cmd = 'soffice'
    soffice_found = False
    
    try:
        subprocess.run(['soffice', '--version'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        soffice_found = True
    except FileNotFoundError:
        # Check standard Windows directories
        paths_to_check = [
            r"C:\Program Files\LibreOffice\program\soffice.com",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.com"
        ]
        for path in paths_to_check:
            if os.path.exists(path):
                soffice_cmd = path
                soffice_found = True
                break
                
    if not soffice_found:
        raise RuntimeError("LibreOffice (soffice) is not installed or not in the PATH. Document conversion requires LibreOffice.")
        
    try:
        if progress_callback:
            progress_callback(30)
            
        cmd = [soffice_cmd, '--headless', '--convert-to', ext_out, '--outdir', outdir, inp]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Poll the LibreOffice process, providing simulated progress
        steps = [40, 50, 60, 70, 80, 90]
        step_idx = 0
        while process.poll() is None:
            time.sleep(0.4)
            if progress_callback and step_idx < len(steps):
                progress_callback(steps[step_idx])
                step_idx += 1
                
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            raise subprocess.CalledProcessError(process.returncode, cmd, stdout, stderr)
            
    except Exception as e:
        raise RuntimeError(f"Error running LibreOffice: {e}")
        
    if os.path.exists(expected_output_path):
        if os.path.abspath(expected_output_path) != os.path.abspath(out):
            try:
                shutil.move(expected_output_path, out)
            except Exception as e:
                raise RuntimeError(f"Error moving converted document to target destination: {e}")
        if progress_callback:
            progress_callback(100)
        if status_callback:
            status_callback("Document conversion successful!")
    else:
        raise RuntimeError("LibreOffice failed to generate the output file.")

def use_pdf2docx(inp, out, progress_callback=None, status_callback=None):
    if status_callback:
        status_callback("Importing pdf2docx library...")
    if progress_callback:
        progress_callback(10)
        
    try:
        from pdf2docx import Converter
    except ImportError:
        if status_callback:
            status_callback("pdf2docx library not found. Installing pdf2docx...")
        try:
            subprocess.run([sys.executable, '-m', 'pip', 'install', 'pdf2docx'], check=True)
            from pdf2docx import Converter
        except Exception as e:
            raise RuntimeError(f"Failed to install pdf2docx: {e}. Please run: pip install pdf2docx")
            
    try:
        if status_callback:
            status_callback("Reading PDF file...")
        if progress_callback:
            progress_callback(30)
            
        cv = Converter(inp)
        total_pages = len(cv.pages) if hasattr(cv, 'pages') else 1
        
        if status_callback:
            status_callback(f"Converting PDF to DOCX ({total_pages} pages)...")
            
        # Convert page-by-page to keep updates highly responsive
        if total_pages > 1:
            for i in range(total_pages):
                if status_callback:
                    status_callback(f"Converting page {i+1} of {total_pages}...")
                cv.convert(out, start=i, end=i+1)
                if progress_callback:
                    percent = 30 + int(((i + 1) / total_pages) * 60)
                    progress_callback(percent)
        else:
            cv.convert(out)
            if progress_callback:
                progress_callback(90)
                
        cv.close()
        if progress_callback:
            progress_callback(100)
        if status_callback:
            status_callback("PDF to DOCX conversion successful!")
    except Exception as e:
        raise RuntimeError(f"Error during PDF to DOCX conversion: {e}")

def convert(inp, out, progress_callback=None, status_callback=None):
    if not os.path.exists(inp):
        raise FileNotFoundError(f"Input file '{inp}' does not exist.")
        
    if os.path.getsize(inp) == 0:
        raise ValueError(f"Input file '{inp}' is empty (0 bytes). Cannot convert empty file.")
        
    ext_in = os.path.splitext(inp)[1].lstrip('.').lower()
    ext_out = os.path.splitext(out)[1].lstrip('.').lower()
    
    if ext_in in ['png', 'jpg', 'jpeg', 'webp']:
        use_pillow(inp, out, progress_callback, status_callback)
    elif ext_in in ['mp4', 'mov', 'avi']:
        use_ffmpeg(inp, out, progress_callback, status_callback)
    elif ext_in in ['docx', 'pptx', 'xlsx']:
        use_libreoffice(inp, out, progress_callback, status_callback)
    elif ext_in == 'pdf' and ext_out == 'docx':
        use_pdf2docx(inp, out, progress_callback, status_callback)
    else:
        raise ValueError(f"Unsupported conversion from .{ext_in} to .{ext_out}")

def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from tkinter import ttk
    
    root = tk.Tk()
    root.title("Konvert - Local File Converter")
    root.geometry("600x480")
    root.resizable(False, False)
    root.configure(bg="#121212")
    
    # Apply a modern style configuration
    style = ttk.Style()
    style.theme_use('clam')
    
    style.configure('TFrame', background='#121212')
    style.configure('Card.TFrame', background='#1e1e1e', borderwidth=1, relief='flat')
    style.configure('TLabel', background='#121212', foreground='#e0e0e0', font=('Segoe UI', 10))
    style.configure('Title.TLabel', background='#121212', foreground='#ffffff', font=('Segoe UI', 24, 'bold'))
    style.configure('Subtitle.TLabel', background='#121212', foreground='#888888', font=('Segoe UI', 9))
    
    style.configure('Card.TLabel', background='#1e1e1e', foreground='#e0e0e0', font=('Segoe UI', 10))
    style.configure('Header.Card.TLabel', background='#1e1e1e', foreground='#ffffff', font=('Segoe UI', 11, 'bold'))
    
    style.configure('TButton', background='#3b82f6', foreground='#ffffff', font=('Segoe UI', 10, 'bold'), borderwidth=0, padding=6)
    style.map('TButton', background=[('active', '#2563eb')], foreground=[('active', '#ffffff')])
    
    style.configure('Secondary.TButton', background='#2d2d2d', foreground='#e0e0e0', font=('Segoe UI', 10), borderwidth=0, padding=6)
    style.map('Secondary.TButton', background=[('active', '#3d3d3d')], foreground=[('active', '#ffffff')])
    
    style.configure('Action.TButton', background='#10b981', foreground='#ffffff', font=('Segoe UI', 12, 'bold'), borderwidth=0, padding=10)
    style.map('Action.TButton', background=[('active', '#059669')])
    
    style.configure("Custom.Horizontal.TProgressbar", thickness=12, troughcolor="#2d2d2d", background="#3b82f6", bordercolor="#2d2d2d", lightcolor="#3b82f6", darkcolor="#3b82f6")
    
    style.configure("TCombobox", fieldbackground="#2d2d2d", background="#1e1e1e", foreground="#ffffff", arrowcolor="#ffffff")
    style.map("TCombobox", fieldbackground=[('readonly', '#2d2d2d')], foreground=[('readonly', '#ffffff')])
    
    # State variables
    input_file_path = tk.StringVar()
    output_file_path = tk.StringVar()
    target_format = tk.StringVar()
    is_converting = tk.BooleanVar(value=False)
    
    # Top Panel Header
    header_frame = ttk.Frame(root)
    header_frame.pack(fill='x', padx=30, pady=(25, 15))
    
    title_label = ttk.Label(header_frame, text="Konvert", style='Title.TLabel')
    title_label.pack(anchor='w')
    subtitle_label = ttk.Label(header_frame, text="Fast, local file converter with no size limits", style='Subtitle.TLabel')
    subtitle_label.pack(anchor='w', pady=(2, 0))
    
    # Main Form Card Frame
    card_frame = ttk.Frame(root, style='Card.TFrame')
    card_frame.pack(fill='both', expand=True, padx=30, pady=(0, 20))
    
    inner_frame = tk.Frame(card_frame, bg="#1e1e1e")
    inner_frame.pack(fill='both', expand=True, padx=25, pady=25)
    
    # Source File Entry Field & Button
    ttk.Label(inner_frame, text="Select Source File", style='Card.TLabel', font=('Segoe UI', 10, 'bold')).pack(anchor='w')
    
    file_select_frame = tk.Frame(inner_frame, bg="#1e1e1e")
    file_select_frame.pack(fill='x', pady=(5, 15))
    
    input_entry = tk.Entry(file_select_frame, textvariable=input_file_path, bg='#2d2d2d', fg='#ffffff', insertbackground='#ffffff', relief='flat', bd=1, font=('Segoe UI', 10), state='readonly')
    input_entry.pack(side='left', fill='x', expand=True, ipady=4, padx=(0, 10))
    
    FORMAT_MAP = {
        'png': ['jpg', 'jpeg', 'webp'],
        'jpg': ['png', 'jpeg', 'webp'],
        'jpeg': ['png', 'jpg', 'webp'],
        'webp': ['png', 'jpg', 'jpeg'],
        'mp4': ['mov', 'avi', 'mkv', 'gif'],
        'mov': ['mp4', 'avi', 'mkv', 'gif'],
        'avi': ['mp4', 'mov', 'mkv', 'gif'],
        'docx': ['pdf'],
        'pptx': ['pdf'],
        'xlsx': ['pdf'],
        'pdf': ['docx']
    }
    
    def on_input_file_changed():
        path = input_file_path.get()
        if not path:
            return
        
        ext = os.path.splitext(path)[1].lstrip('.').lower()
        if ext in FORMAT_MAP:
            formats = FORMAT_MAP[ext]
            format_dropdown['values'] = formats
            format_dropdown.set(formats[0])
            format_dropdown.config(state='readonly')
            update_output_path()
        else:
            format_dropdown['values'] = []
            format_dropdown.set('')
            format_dropdown.config(state='disabled')
            output_file_path.set('')
            messagebox.showerror("Unsupported Format", f"File format .{ext} is not supported.")
            
    def browse_input():
        file_path = filedialog.askopenfilename(
            title="Choose File to Convert",
            filetypes=[
                ("All Supported Files", "*.png;*.jpg;*.jpeg;*.webp;*.mp4;*.mov;*.avi;*.docx;*.pptx;*.xlsx;*.pdf"),
                ("Images (*.png;*.jpg;*.jpeg;*.webp)", "*.png;*.jpg;*.jpeg;*.webp"),
                ("Videos (*.mp4;*.mov;*.avi)", "*.mp4;*.mov;*.avi"),
                ("Office Documents (*.docx;*.pptx;*.xlsx)", "*.docx;*.pptx;*.xlsx"),
                ("PDF Documents (*.pdf)", "*.pdf"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            clean_path = file_path.replace('\\', '/')
            input_file_path.set(clean_path)
            on_input_file_changed()
            
    browse_btn = ttk.Button(file_select_frame, text="Browse...", command=browse_input)
    browse_btn.pack(side='right')
    
    # Destination Format and Output Directory Row
    options_frame = tk.Frame(inner_frame, bg="#1e1e1e")
    options_frame.pack(fill='x', pady=(0, 15))
    
    # Target Format Select dropdown
    format_frame = tk.Frame(options_frame, bg="#1e1e1e")
    format_frame.pack(side='left', fill='y', padx=(0, 20))
    
    ttk.Label(format_frame, text="Target Format", style='Card.TLabel', font=('Segoe UI', 10, 'bold')).pack(anchor='w', pady=(0, 5))
    
    format_dropdown = ttk.Combobox(format_frame, textvariable=target_format, state='disabled', width=10, font=('Segoe UI', 10))
    format_dropdown.pack(anchor='w')
    
    def on_format_selected(event):
        update_output_path()
        
    format_dropdown.bind("<<ComboboxSelected>>", on_format_selected)
    
    # Destination Save As text field
    dest_frame = tk.Frame(options_frame, bg="#1e1e1e")
    dest_frame.pack(side='right', fill='x', expand=True)
    
    ttk.Label(dest_frame, text="Save To", style='Card.TLabel', font=('Segoe UI', 10, 'bold')).pack(anchor='w', pady=(0, 5))
    
    dest_select_frame = tk.Frame(dest_frame, bg="#1e1e1e")
    dest_select_frame.pack(fill='x')
    
    output_entry = tk.Entry(dest_select_frame, textvariable=output_file_path, bg='#2d2d2d', fg='#ffffff', insertbackground='#ffffff', relief='flat', bd=1, font=('Segoe UI', 10), state='readonly')
    output_entry.pack(side='left', fill='x', expand=True, ipady=4, padx=(0, 10))
    
    def update_output_path():
        inp = input_file_path.get()
        fmt = target_format.get()
        if not inp or not fmt:
            return
        
        dir_name, file_name = os.path.split(inp)
        base_name, _ = os.path.splitext(file_name)
        new_file_name = f"{base_name}.{fmt}"
        output_file_path.set(os.path.join(dir_name, new_file_name).replace('\\', '/'))
        
    def browse_output():
        if not input_file_path.get():
            return
        
        current_out = output_file_path.get()
        ext = target_format.get()
        
        file_path = filedialog.asksaveasfilename(
            title="Save Converted File As",
            initialfile=os.path.basename(current_out) if current_out else "",
            initialdir=os.path.dirname(current_out) if current_out else "",
            filetypes=[(f"{ext.upper()} File", f"*.{ext}"), ("All Files", "*.*")]
        )
        if file_path:
            output_file_path.set(file_path.replace('\\', '/'))
            
    save_as_btn = ttk.Button(dest_select_frame, text="Save As...", command=browse_output, style='Secondary.TButton')
    save_as_btn.pack(side='right')
    
    # Progress Indicators
    progress_status_frame = tk.Frame(inner_frame, bg="#1e1e1e")
    progress_status_frame.pack(fill='x', pady=(10, 15))
    
    status_label = ttk.Label(progress_status_frame, text="Ready", style='Card.TLabel')
    status_label.pack(anchor='w', pady=(0, 5))
    
    progress_bar = ttk.Progressbar(progress_status_frame, style="Custom.Horizontal.TProgressbar", mode='determinate')
    progress_bar.pack(fill='x')
    
    def update_gui_status(text):
        root.after(0, lambda: status_label.config(text=text))
        
    def update_gui_progress(val):
        root.after(0, lambda: progress_bar.config(value=val))
        
    def set_gui_state(enabled):
        state = 'normal' if enabled else 'disabled'
        browse_btn.config(state=state)
        save_as_btn.config(state=state)
        if enabled and input_file_path.get():
            format_dropdown.config(state='readonly')
        else:
            format_dropdown.config(state='disabled')
        convert_btn.config(state=state)
        is_converting.set(not enabled)
        
    def start_conversion():
        inp = input_file_path.get()
        out = output_file_path.get()
        
        if not inp:
            messagebox.showwarning("No Input", "Please select a source file first.")
            return
        if not out:
            messagebox.showwarning("No Output", "Please choose an output format and location.")
            return
            
        set_gui_state(False)
        update_gui_progress(0)
        
        def run():
            try:
                convert(inp, out, progress_callback=update_gui_progress, status_callback=update_gui_status)
                update_gui_progress(100)
                update_gui_status("Success: Conversion completed!")
                root.after(0, lambda: messagebox.showinfo("Success", f"File converted successfully!\nSaved to:\n{out}"))
            except Exception as e:
                update_gui_progress(0)
                update_gui_status(f"Error: {str(e)}")
                root.after(0, lambda: messagebox.showerror("Conversion Failed", f"An error occurred during conversion:\n\n{str(e)}"))
            finally:
                root.after(0, lambda: set_gui_state(True))
                
        threading.Thread(target=run, daemon=True).start()
        
    convert_btn = ttk.Button(inner_frame, text="CONVERT FILE", style='Action.TButton', command=start_conversion)
    convert_btn.pack(fill='x', side='bottom', pady=(10, 0))
    
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()

if __name__ == '__main__':
    if len(sys.argv) == 1:
        # Launch GUI if no arguments are provided
        try:
            run_gui()
        except Exception as e:
            print(f"Error starting GUI: {e}")
            print("Running in fallback CLI help mode:")
            print("Usage: python konverter.py <input_file> <output_file>")
            sys.exit(1)
    elif len(sys.argv) == 2 and sys.argv[1] in ('--gui', '-g'):
        try:
            run_gui()
        except Exception as e:
            print(f"Error starting GUI: {e}")
            sys.exit(1)
    elif len(sys.argv) == 3:
        # Run CLI with responsive progress feedback
        inp = sys.argv[1]
        out = sys.argv[2]
        
        def cli_status_callback(status):
            msg = f"[Status] {status}"
            if len(msg) > 79:
                msg = msg[:76] + "..."
            print(f"\r{msg:<79}", end="", flush=True)

        def cli_progress_callback(percent):
            bar_length = 30
            filled_length = int(round(bar_length * percent / 100))
            bar = '=' * filled_length + '-' * (bar_length - filled_length)
            msg = f"[Progress] [{bar}] {percent}%"
            print(f"\r{msg:<79}", end="", flush=True)
            
        print(f"Starting conversion: {os.path.basename(inp)} -> {os.path.basename(out)}")
        try:
            convert(inp, out, progress_callback=cli_progress_callback, status_callback=cli_status_callback)
            print("\nConversion successfully completed!")
        except Exception as e:
            print(f"\nError: {e}")
            sys.exit(1)
    else:
        print("Usage:")
        print("  GUI Mode: python konverter.py")
        print("  CLI Mode: python konverter.py <input_file> <output_file>")
        sys.exit(1)