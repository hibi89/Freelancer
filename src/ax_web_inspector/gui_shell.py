"""Responsive navigation and a persistent action/status footer."""
from tkinter import ttk


def mount_workspace(panel):
    """Keep native tabs available on narrow screens and for keyboard use."""
    body = ttk.Frame(panel)
    body.pack(fill='both', expand=True)
    body.rowconfigure(0, weight=1)
    body.columnconfigure(1, weight=1)
    sidebar = ttk.Frame(body, style='AX.Card.TFrame', padding=12, width=174)
    sidebar.grid(row=0, column=0, sticky='ns', padx=(0, 12))
    workspace = ttk.Frame(body)
    workspace.grid(row=0, column=1, sticky='nsew')
    def resize(event):
        if event.width < 900:
            sidebar.grid_remove()
        else:
            sidebar.grid()
    body.bind('<Configure>', resize, add='+')
    return workspace, sidebar


def mount_navigation(sidebar, tabs, settings, results):
    ttk.Label(sidebar, text='AX  /  INSPECTOR', style='AX.CardTitle.TLabel').pack(anchor='w', pady=(4, 16))
    buttons = []
    for tab, label in ((settings, '01  새 웹 검사'), (results, '02  진단 대시보드')):
        button = ttk.Button(sidebar, text=label, command=lambda page=tab: tabs.select(page))
        button.pack(fill='x', pady=(0, 6))
        buttons.append((tab, button))
    ttk.Label(sidebar, text='로컬 실행 · 개발 검증', style='AX.Card.TLabel').pack(side='bottom', anchor='w')
    def selected(_=None):
        for tab, button in buttons:
            button.configure(style='AX.Primary.TButton' if tabs.select() == str(tab) else 'TButton')
    tabs.bind('<<NotebookTabChanged>>', selected, add='+')
    selected()
    return buttons


def reserve_footer(panel):
    footer = ttk.Frame(panel)
    footer.pack(side='bottom', fill='x', pady=(8, 0))
    return footer


def mount_tabs(tabs):
    tabs.pack(side='top', fill='both', expand=True)


def adaptive_wrap(label, parent, *, margin=12):
    def resize(event):
        label.configure(wraplength=max(100, event.width - margin))
    parent.bind('<Configure>', resize, add='+')
