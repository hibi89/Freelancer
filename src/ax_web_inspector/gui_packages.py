"""Package selection cards backed by the existing package variable."""
from tkinter import ttk

DESCRIPTIONS = {
    'STANDARD': '접속 · 링크 · 리소스 오류',
    'DELUXE': 'SEO · 모바일 · 접근성 · 성능 · 구조',
    'PREMIUM': '전체 진단 · 점수 후보 · 개선 우선순위',
}


def mount_package_cards(parent, variable, packages):
    """Show only the packages allowed by the existing deployment profile."""
    frame = ttk.Frame(parent)
    frame.pack(fill='x', pady=(4, 2))
    cards = []
    for package in packages:
        card = ttk.Frame(frame, style='AX.Card.TFrame', padding=8)
        button = ttk.Radiobutton(card, text=package, value=package, variable=variable,
                                 style='AX.Package.TRadiobutton')
        button.pack(anchor='w')
        ttk.Label(card, text=DESCRIPTIONS[package], style='AX.Card.TLabel',
                  wraplength=150).pack(anchor='w', pady=(4, 0))
        cards.append((card, button))
    columns = None

    def resize(event):
        nonlocal columns
        count = min(len(cards), max(1, event.width // 190))
        if count == columns:
            return
        columns = count
        for i in range(len(cards)):
            frame.columnconfigure(i, weight=1 if i < count else 0, uniform='package' if i < count else '')
        for i, (card, _) in enumerate(cards):
            row, col = divmod(i, count)
            card.grid(row=row, column=col, sticky='nsew', padx=(0, 5), pady=(0, 5))
    frame.bind('<Configure>', resize, add='+')
    # Initial layout before the first geometry notification.
    for i, (card, _) in enumerate(cards):
        card.grid(row=i, column=0, sticky='ew', pady=(0, 5))
    frame.columnconfigure(0, weight=1)
    return tuple(button for _, button in cards)
