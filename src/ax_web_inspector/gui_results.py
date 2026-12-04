"""Local result dashboard. No external calls or invented scores."""
import tkinter as tk
from tkinter import ttk
from .gui_insights import open_insights
from .gui_visuals import OutcomeStrip, mount_detail, outcome_counts, metric_rows
from .gui_overview import OverviewCards, responsive_filters
from .gui_style import scrollable_settings, bind_settings_focus, STATUS_COLORS
from .orchestrator_priority import ADVICE
from .link_evidence import link_detail
from .ui_evidence import element_detail
from .site_evidence import seo_detail, observed_paths, path_detail

OUTCOMES = ('PASS', 'FAIL', 'WARN', 'NOT_RUN', 'ERROR')
SEVERITIES = ('HIGH', 'MEDIUM', 'INFO')
ALL = '전체'
COLUMNS = ('req', 'rule', 'page', 'viewport', 'outcome', 'severity', 'count')


def select_rows(rows, *, outcome=ALL, severity=ALL, page=ALL, req=ALL, viewport=ALL):
    return [row for row in rows if all(
        value == ALL or str(row[key]) == value
        for key, value in (('outcome', outcome), ('severity', severity), ('page', page), ('req', req), ('viewport', viewport))
    )]


def result_summary(result):
    if not result:
        return '진단 결과 없음'
    text = f"{result.get('package', '패키지 미기록')} · {result.get('mode', '모드 미기록')} · 부분 진단"
    coverage = result.get('coverage')
    if coverage:
        text += f" | 수신 {coverage['received']}/{coverage['requested']}페이지"
        if coverage['cancelled']:
            text += ' | 취소'
        if coverage['failures']:
            text += f" | 실패 {len(coverage['failures'])}건"
    if result.get('package') == 'PREMIUM':
        score = result.get('score_readiness', {})
        value = score.get('score')
        if score.get('status') == 'MEASURED_CANDIDATE' and result.get('mode') == 'SCOPED_BROWSER_PARTIAL' and type(value) in (int, float) and 0 <= value <= 100:
            text += f' | 관측 범위 점수 후보 {value:.2f}/100 (판매용 확정 아님)'
        else:
            text += ' | 종합 점수 INCOMPLETE'
    return text


class ResultDashboard(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.findings = []
        self.result = None
        self.insight_window = None
        self.traces = []
        self.summary = tk.StringVar(value='진단 결과 없음')
        self.detail = tk.StringVar(value='결과를 선택하면 관측 근거가 표시됩니다.')
        self.overview = tk.StringVar(value='진단 결과 없음')
        # The result body may exceed the available height on Windows DPI.
        # Keep all controls and the table reachable without shrinking to zero.
        self.canvas, content = scrollable_settings(self)
        header = ttk.Frame(content)
        header.pack(fill='x', pady=(0, 3))
        self.insights_button = ttk.Button(header, text='상세 진단', command=self.show_insights, state='disabled')
        self.insights_button.pack(side='right', padx=(4, 0))
        ttk.Label(header, textvariable=self.overview, wraplength=500).pack(side='left', fill='x', expand=True)
        self.cards = OverviewCards(content, metric_rows)
        self.cards.pack(fill='x', pady=(4, 2))
        self.outcomes = OutcomeStrip(content, self.select_outcome)
        self.outcomes.pack(fill='x', pady=(2, 3))
        ttk.Label(content, textvariable=self.summary, wraplength=780).pack(anchor='w', pady=(0, 5))
        filters = ttk.Frame(content)
        filters.pack(fill='x')
        self.filters = {}
        self.boxes = {}
        pairs = []
        for key, label, values in (
            ('outcome', '결과', OUTCOMES), ('severity', '중요도', SEVERITIES),
            ('page', '페이지 ID', ()), ('req', '검사 종류', ()),
            ('viewport', '화면', ('1280x720', '390x844')),
        ):
            title = ttk.Label(filters, text=label)
            variable = tk.StringVar(value=ALL)
            box = ttk.Combobox(filters, textvariable=variable, values=(ALL, *values), width=10, state='readonly')
            pairs.append((title, box))
            box.bind('<<ComboboxSelected>>', self.refresh)
            self.filters[key] = variable
            self.boxes[key] = box
        reset = ttk.Button(filters, text='필터 초기화', command=self.reset_filters)
        responsive_filters(filters, pairs, reset)
        holder = ttk.Frame(content)
        holder.pack(fill='both', expand=True, pady=(5, 0))
        self.rows = ttk.Treeview(holder, columns=COLUMNS, show='headings', selectmode='browse', height=7)
        for col, title, width in zip(COLUMNS, ('REQ', '검사 규칙', '페이지', '화면', '결과', '중요도', '건수'), (55, 240, 55, 85, 85, 80, 60)):
            self.rows.heading(col, text=title)
            self.rows.column(col, width=width, minwidth=45, stretch=col == 'rule')
        self.rows.grid(row=0, column=0, sticky='nsew')
        y = ttk.Scrollbar(holder, orient='vertical', command=self.rows.yview)
        x = ttk.Scrollbar(holder, orient='horizontal', command=self.rows.xview)
        y.grid(row=0, column=1, sticky='ns')
        x.grid(row=1, column=0, sticky='ew')
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        self.rows.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        self.detail_body = mount_detail(content, self.detail)
        bind_settings_focus(self.canvas, content)
        self.rows.bind('<<TreeviewSelect>>', self.show_detail)
        for key, color in STATUS_COLORS.items():
            self.rows.tag_configure(key, foreground=color)

    def select_outcome(self, outcome):
        self.filters['outcome'].set(ALL if self.filters['outcome'].get() == outcome else outcome)
        self.refresh()

    def reset_filters(self):
        for variable in self.filters.values():
            variable.set(ALL)
        self.refresh()

    def show_insights(self):
        if self.insight_window is not None and self.insight_window.winfo_exists():
            self.insight_window.lift()
            self.insight_window.focus_set()
            return
        self.insight_window = open_insights(self, self.result)

    def set_result(self, result):
        if self.insight_window is not None and self.insight_window.winfo_exists():
            self.insight_window.destroy()
        self.insight_window = None
        self.result = result
        self.insights_button.configure(state='normal' if result and result.get('package') in ('DELUXE', 'PREMIUM') else 'disabled')
        self.findings = list(result.get('findings', ())) if result else []
        self.traces = list(result.get('check_trace', ())) if result else []
        if len(self.traces) != len(self.findings):
            self.traces = []
        self.overview.set(result_summary(result))
        self.cards.set_result(result)
        self.outcomes.update_counts(self.findings, result is not None)
        self.boxes['page'].configure(values=(ALL, *sorted({str(r['page']) for r in self.findings}, key=int)))
        self.boxes['req'].configure(values=(ALL, *sorted({r['req'] for r in self.findings})))
        self.reset_filters()

    def refresh(self, *_):
        self.rows.delete(*self.rows.get_children())
        self.detail.set('결과를 선택하면 관측 근거가 표시됩니다.')
        filters = {k: v.get() for k, v in self.filters.items()}
        selected = 0
        for index, row in enumerate(self.findings):
            if select_rows([row], **filters):
                self.rows.insert('', 'end', iid=str(index), values=tuple(row[k] for k in COLUMNS), tags=(row['outcome'],))
                selected += 1
        counts = outcome_counts(self.findings)
        counts_text = ' · '.join(f'{key} {counts[key]}' for key in OUTCOMES)
        self.summary.set(f'표시 {selected}/{len(self.findings)}건 | {counts_text}')

    def show_detail(self, *_):
        selection = self.rows.selection()
        if not selection:
            self.detail.set('결과를 선택하면 관측 근거가 표시됩니다.')
            return
        index = int(selection[0])
        req, rule, page, viewport, outcome, severity, count = self.rows.item(selection[0], 'values')
        caveat = '미측정 또는 오류이며 통과로 계산하지 않습니다.' if outcome in ('NOT_RUN', 'ERROR') else '관측된 규칙 결과이며 전체 사이트의 품질을 보증하지 않습니다.'
        trace = self.traces[index] if self.traces else {}
        check = trace.get('check_id') or '미기록'
        stamp = trace.get('observed_at') or '미기록'
        evidence = ', '.join(trace.get('evidence_ids', ())) or '미기록'
        if req == 'R04' and rule.startswith('link_http_'):
            targets = link_detail((self.result or {}).get('link_evidence', []), int(page), outcome)
            if targets:
                caveat += '\n같은 출발 페이지·결과 그룹의 대상: ' + targets
        for entry in (self.result or {}).get('ui_evidence', []):
            if (entry['page'], entry['viewport'], entry['rule']) == (int(page), viewport, rule):
                preview = {**entry, 'elements': entry['elements'][:8]}
                caveat += '\n' + element_detail(preview)
                if len(entry['elements']) > 8:
                    caveat += f" 외 {len(entry['elements'])-8}개 (전체는 보고서 확인)"
                break
        if req == 'R06':
            for entry in (self.result or {}).get('seo_evidence', []):
                if (entry['page'], entry['viewport'], entry['rule']) == (int(page), viewport, rule):
                    caveat += '\n' + seo_detail(entry)
                    break
        if req == 'R10' and self.result and 0 <= int(page) < self.result.get('page_count', 0):
            paths = observed_paths(self.result.get('edges', []), self.result['page_count'])
            caveat += '\n' + path_detail(paths[int(page)])
        if outcome in ('WARN','FAIL'):
            caveat += '\n개선 방향: ' + ADVICE.get(rule, '해당 검사 근거를 확인하고 재현한 뒤 개선 여부를 판단하십시오.')
        self.detail.set(f'{req} · {rule} | 페이지 ID {page} | 화면 {viewport or "공통"}\n결과 {outcome} · 중요도 {severity} · 관측 건수 {count}\n검사 ID {check} | 근거 {evidence} | 관측 시각 {stamp}\n{caveat}')
