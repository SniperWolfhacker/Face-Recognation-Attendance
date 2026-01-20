import tkinter as tk
from tkinter import ttk
import time
import threading

class LoadingSplash:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Starting System")
        
        # Remove title bar (Make it look like a splash overlay)
        self.root.overrideredirect(True)
        
        # Always on top
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.95) # Slight transparency
        
        # Center on screen
        w = 400
        h = 150
        ws = self.root.winfo_screenwidth()
        hs = self.root.winfo_screenheight()
        x = (ws/2) - (w/2)
        y = (hs/2) - (h/2)
        self.root.geometry('%dx%d+%d+%d' % (w, h, x, y))
        
        # Styling
        self.root.configure(bg='#0f172a')
        
        label = tk.Label(self.root, text="🚀 Face Attendance System", font=("Helvetica", 16, "bold"), fg="white", bg='#0f172a')
        label.pack(pady=(20, 10))
        
        self.status = tk.Label(self.root, text="Initializing...", font=("Helvetica", 10), fg="#94a3b8", bg='#0f172a')
        self.status.pack(pady=5)
        
        # Progress Bar
        style = ttk.Style()
        style.theme_use('default')
        style.configure("green.Horizontal.TProgressbar", background='#3b82f6', troughcolor='#1e293b', bordercolor='#0f172a')
        
        self.progress = ttk.Progressbar(self.root, style="green.Horizontal.TProgressbar", orient="horizontal", length=300, mode="determinate")
        self.progress.pack(pady=10)

    def update_progress(self, val, text):
        self.progress['value'] = val
        self.status.config(text=text)
        self.root.update()

    def close(self):
        self.root.destroy()

if __name__ == "__main__":
    # Test run
    splash = LoadingSplash()
    for i in range(101):
        splash.update_progress(i, f"Loading modules... {i}%")
        time.sleep(0.02)
    splash.close()
