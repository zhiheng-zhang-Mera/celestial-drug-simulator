"""Shared interaction evidence cards."""
import tkinter as tk
import webbrowser
from src.frontend import theme as ui
PAPER = ui.PAPER


class InteractionPanel:
    def _interaction_block(self, parent, pair, wrap):
        base = PAPER['bgElevated']
        card = ui.card(parent, bg=base)
        card.outer.pack(fill='x', pady=(0, 10))

        head = tk.Frame(card, bg=base)
        head.pack(fill='x')
        ui.text(head, ' × '.join(pair['names']), size=11, weight='bold',
                bg=base).pack(side='left')
        ui.status_pill(head, pair['status'], bg=base).pack(side='left', padx=(8, 0))

        raw = tk.Frame(card, bg=base)
        raw.pack(fill='x', pady=(2, 0))
        ui.mono(raw, '目录状态 ' + (pair['result_status'] or '未记录'), size=7).pack(side='left')
        ui.mono(raw, '标签状态 ' + (pair['label_status'] or '未记录'), size=7).pack(
            side='left', padx=(12, 0))
        if pair.get('evidence_grade_label') or pair.get('evidence_grade'):
            grade = tk.Frame(card, bg=base)
            grade.pack(fill='x', pady=(2, 0))
            ui.text(grade, '证据等级：' + (pair.get('evidence_grade_label') or '未记录'),
                    size=8, fg=PAPER['ink2'], bg=base).pack(anchor='w')
            if pair.get('evidence_grade'):
                ui.mono(grade, pair['evidence_grade'], size=7).pack(anchor='w', pady=(1, 0))

        lines = tk.Frame(card, bg=base)
        lines.pack(fill='x', pady=(8, 0))
        ui.eyebrow(lines, '个体作用 · 交叉作用的两端', bg=base).pack(anchor='w')
        for caption, person, pd in (
                ('A · ' + pair['a']['name'], pair['a'], pair.get('pd_individual_a')),
                ('B · ' + pair['b']['name'], pair['b'], pair.get('pd_individual_b'))):
            row = tk.Frame(lines, bg=base)
            row.pack(fill='x', pady=(4, 0))
            ui.text(row, caption, size=9, weight='bold', fg=PAPER['ink'], bg=base).pack(anchor='w')
            if pd:
                pd_line = ui.text(row, 'PD：' + pd['summary'], size=9, fg=PAPER['ink'],
                                  bg=base, wraplength=max(220, wrap - 40))
                pd_line.pack(fill='x')
                self._report_labels.append(pd_line)
            line = ui.text(
                row, f"机制线索：{person['summary']} · 主要影响部位：{person['region_text']}",
                size=9, fg=PAPER['ink2'], bg=base, wraplength=max(220, wrap - 40))
            line.pack(fill='x')
            self._report_labels.append(line)

        self._card_heading(card, '交叉作用', base)
        cross = ui.text(card, pair['summary'], size=10, fg=PAPER['ink'], bg=base,
                        wraplength=max(220, wrap - 32))
        cross.pack(fill='x', pady=(3, 0))
        self._report_labels.append(cross)

        combined = pair.get('combined_effect')
        if combined:
            self._card_heading(card, '综合作用', base)
            if combined.get('headline'):
                headline = ui.text(card, combined['headline'], size=11, weight='bold',
                                   fg=PAPER['ink'], bg=base,
                                   wraplength=max(220, wrap - 32))
                headline.pack(fill='x', pady=(2, 0))
                self._report_labels.append(headline)
            for item in combined.get('items') or []:
                bullet = ui.text(card, '· ' + item, size=9, fg=PAPER['ink2'], bg=base,
                                 wraplength=max(220, wrap - 40))
                bullet.pack(fill='x', pady=(2, 0))
                self._report_labels.append(bullet)
            if combined.get('note'):
                note = ui.text(card, combined['note'], size=8, fg=PAPER['ink3'], bg=base,
                               wraplength=max(220, wrap - 32))
                note.pack(fill='x', pady=(3, 0))
                self._report_labels.append(note)

        if pair.get('not_computed'):
            boundary = ui.text(card, pair['not_computed'], size=8, fg=PAPER['ink3'],
                               bg=base, wraplength=max(220, wrap - 32))
            boundary.pack(fill='x', pady=(3, 0))
            self._report_labels.append(boundary)

        if pair['studies']:
            self._card_heading(card, '研究观察（仅展示，不预测）', base)
            for study in pair['studies']:
                self._study_row(card, study, wrap)
        else:
            ui.text(card, '本资料库未收录该组合的研究观察。', size=9, fg=PAPER['ink3'],
                    bg=base, wraplength=max(220, wrap - 32)).pack(fill='x', pady=(3, 0))

        sections = [section for section in (pair.get('disclosure_sections') or [])
                    if section.get('id') != 'combined_effect']
        if sections:
            self._card_heading(card, '详细披露（可展开）', base)
            for section in sections:
                disclosure = ui.Disclosure(card, section['title'], bg=base)
                disclosure.pack(fill='x', pady=(2, 0))
                body = disclosure.body
                if section.get('body'):
                    label = ui.text(body, section['body'], size=9, fg=PAPER['ink2'],
                                    bg=base, wraplength=max(210, wrap - 56))
                    label.pack(fill='x', pady=(2, 0))
                    self._report_labels.append(label)
                for item in section.get('items') or []:
                    line = tk.Frame(body, bg=base)
                    line.pack(fill='x', pady=(2, 0))
                    text = ui.text(line, '· ' + item['text'], size=9, fg=PAPER['ink2'],
                                   bg=base, wraplength=max(200, wrap - 70))
                    text.pack(fill='x')
                    self._report_labels.append(text)
                    source = str(item.get('source') or '')
                    if source.startswith('http'):
                        ui.FlatButton(line, '打开来源 ↗', kind='link',
                                      command=lambda url=source: webbrowser.open(url)).pack(
                            anchor='w')
                    elif source:
                        source_label = ui.mono(line, '来源：' + source, size=7,
                                               wraplength=max(200, wrap - 70))
                        source_label.pack(anchor='w')
                        self._report_labels.append(source_label)

        if pair['sources']:
            sources = tk.Frame(card, bg=base)
            sources.pack(fill='x', pady=(8, 0))
            ui.eyebrow(sources, '来源链接', bg=base).pack(anchor='w')
            for index, url in enumerate(pair['sources'], 1):
                ui.FlatButton(sources, f'来源 {index} ↗', kind='link',
                              command=lambda target=url: webbrowser.open(target)).pack(
                    anchor='w', pady=(1, 0))
        else:
            ui.text(card, '来源链接：未记录。', size=8, fg=PAPER['ink3'],
                    bg=base).pack(anchor='w', pady=(8, 0))
