"""Step-based settings screen connected to the existing inspection controller."""
import tkinter as tk
from tkinter import ttk
from .gui_controls import mount_modes, SettingsLock
from .gui_packages import mount_package_cards
from .gui_shell import adaptive_wrap
from .gui_style import bind_settings_focus


def mount_settings(app, parent, canvas, packages):
    app.package = tk.StringVar(master=parent, value=packages[-1])
    app.package_hint = tk.StringVar(master=parent)
    app.mode = tk.StringVar(master=parent, value='SYNTHETIC_ONLY')
    app.url = tk.StringVar(master=parent)
    app.additional_pages = tk.StringVar(master=parent)
    app.additional_resources = tk.StringVar(master=parent)
    app.scope_preview = tk.StringVar(master=parent)
    app.approved = tk.BooleanVar(master=parent, value=False)
    app.terms_checked = tk.BooleanVar(master=parent, value=False)
    app.output = tk.StringVar(master=parent)

    def heading(frame, title):
        ttk.Label(frame, text=title, style='AX.Section.TLabel').pack(anchor='w', pady=(0, 4))

    def note(frame, **kwargs):
        label = ttk.Label(frame, style='AX.Subtitle.TLabel', wraplength=260, **kwargs)
        label.pack(fill='x', pady=(2, 4))
        adaptive_wrap(label, frame)
        return label

    def entry(frame, title, variable):
        note(frame, text=title)
        field = ttk.Entry(frame, textvariable=variable)
        field.pack(fill='x', pady=(0, 4))
        return field

    heading(parent, '01  검사 상품')
    app.package_cards = mount_package_cards(parent, app.package, packages)
    note(parent, textvariable=app.package_hint)
    ttk.Separator(parent).pack(fill='x', pady=8)
    split = ttk.Frame(parent)
    split.pack(fill='x')
    modes = ttk.Frame(split)
    scope = ttk.Frame(split)
    heading(modes, '02  검사 방식')
    app.mode_buttons = mount_modes(modes, app.mode)
    heading(scope, '03  검사 대상 및 허가 범위')
    app.url_entry = entry(scope, '진단 URL · 명시적 허가가 있는 공개 사이트만', app.url)
    entry(scope, '추가 허가 URL · 같은 출처, 공백 구분, 총 10페이지 이하', app.additional_pages)
    entry(scope, '추가 허가 자원 URL · 같은 출처, 공백 구분, 최대 40개', app.additional_resources)
    note(scope, textvariable=app.scope_preview)
    ttk.Checkbutton(scope, text='대상 URL 검사 권한 확인', variable=app.approved).pack(anchor='w')
    ttk.Checkbutton(scope, text='서비스 약관 및 읽기 전용 범위 확인', variable=app.terms_checked).pack(anchor='w')

    wide = None

    def reflow(event=None):
        nonlocal wide
        width = event.width if event is not None else split.winfo_width()
        use_wide = width >= 820
        if wide == use_wide:
            return
        wide = use_wide
        split.columnconfigure(0, weight=1 if not wide else 2)
        split.columnconfigure(1, weight=3 if wide else 0)
        modes.grid(row=0, column=0, sticky='nsew', padx=(0, 12 if wide else 0))
        scope.grid(row=0 if wide else 1, column=1 if wide else 0,
                   sticky='nsew', pady=(0 if wide else 8, 0))

    split.bind('<Configure>', reflow, add='+')
    reflow()
    ttk.Separator(parent).pack(fill='x', pady=8)
    heading(parent, '04  보고서 저장 위치')
    line = ttk.Frame(parent)
    line.pack(fill='x', pady=(2, 4))
    ttk.Entry(line, textvariable=app.output).pack(side='left', fill='x', expand=True)
    ttk.Button(line, text='저장 폴더', command=app.choose).pack(side='right', padx=(6, 0))
    note(parent, text='HTML · PDF · JSON은 새 로컬 폴더에 저장됩니다.')
    for field in (app.url, app.additional_pages, app.additional_resources, app.mode, app.package):
        field.trace_add('write', app.scope_changed)
    bind_settings_focus(canvas, parent)
    app.settings_lock = SettingsLock(parent)
    return split
