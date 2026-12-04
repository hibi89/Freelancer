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


def mount_action_bar(parent, start, cancel, open_saved, show_help):
    """Keep every action reachable as the window width and font size change."""
    line = ttk.Frame(parent)
    line.pack(fill='x')
    buttons = (
        ttk.Button(line, text='개발 진단 실행', command=start, style='AX.Primary.TButton'),
        ttk.Button(line, text='취소 요청', command=cancel, state='disabled'),
        ttk.Button(line, text='보고서 폴더 열기', command=open_saved, state='disabled'),
        ttk.Button(line, text='도움말', command=show_help),
    )
    columns = None

    def reflow(event=None):
        nonlocal columns
        width = event.width if event is not None else line.winfo_width()
        required = sum(button.winfo_reqwidth() + 6 for button in buttons)
        count = 4 if width >= required else 2
        if count == columns:
            return
        columns = count
        for i in range(4):
            line.columnconfigure(i, weight=1 if i < count else 0)
        for i, button in enumerate(buttons):
            row, col = divmod(i, count)
            button.grid(row=row, column=col, sticky='ew', padx=(0, 6), pady=(0, 2))

    line.bind('<Configure>', reflow, add='+')
    reflow()
    return buttons
