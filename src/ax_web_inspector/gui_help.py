"""Read-only local usage guide with a single reusable window."""
import tkinter as tk
from tkinter import ttk


def show_guide(parent, existing, content):
    if existing is not None and existing.winfo_exists():
        existing.deiconify()
        existing.lift()
        existing.focus_set()
        return existing
    window = tk.Toplevel(parent)
    window.title('AX Web Inspector — 사용 안내')
    window.configure(background='#101625')
    window.geometry('680x520')
    window.minsize(420, 300)
    window.transient(parent.winfo_toplevel())
    outer = ttk.Frame(window, padding=14)
    outer.pack(fill='both', expand=True)
    ttk.Label(outer, text='사용 안내', style='AX.Title.TLabel').pack(anchor='w')
    ttk.Label(outer, text='로컬 검사 · 권한 · 결과 확인', style='AX.Subtitle.TLabel').pack(anchor='w', pady=(2, 8))
    ttk.Button(outer, text='닫기', command=window.destroy).pack(side='bottom', anchor='e', pady=(8, 0))
    frame = ttk.Frame(outer)
    frame.pack(fill='both', expand=True)
    scroll = ttk.Scrollbar(frame, orient='vertical')
    scroll.pack(side='right', fill='y')
    body = tk.Text(frame, wrap='word', padx=12, pady=10, yscrollcommand=scroll.set,
                   background='#111b2e', foreground='#eef3ff', selectbackground='#35487e',
                   selectforeground='#eef3ff', insertbackground='#eef3ff', relief='flat',
                   takefocus=True)
    body.pack(side='left', fill='both', expand=True)
    scroll.configure(command=body.yview)
    body.insert('1.0', content)
    body.configure(state='disabled')
    window.bind('<Escape>', lambda _: window.destroy())
    body.focus_set()
    return window
