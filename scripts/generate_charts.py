"""Generate dark-themed static SVG charts from data/final_results_4way.json."""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "final_results_4way.json"
TASKS_PATH = ROOT / "tasks.json"
CHARTS_DIR = ROOT / "charts"

MODELS = [
    ("neon-high", "neon high", "#38bdf8"),
    ("astra-6.2-ultra", "Astra 6.2 ultra", "#a78bfa"),
    ("astra-6.3-xhigh", "Astra 6.3 xhigh", "#34d399"),
    ("neon-task", "neon task", "#f59e0b"),
]
MODEL_COLOR = {k: c for k, _, c in MODELS}
MODEL_LABEL = {k: l for k, l, _ in MODELS}

SHORT_TASK_NAMES = {
    "T1": "T1 物理常识陷阱",
    "T2": "T2 竞赛组合概率",
    "T3": "T3 滑动窗口中位数",
    "T4": "T4 异步限流审计",
    "T5": "T5 物理引擎 HTML",
    "T6": "T6 手写矢量 SVG",
    "T7": "T7 八重硬约束写作",
    "T8": "T8 转化率异常诊断",
    "T9": "T9 高并发告警架构",
    "T10": "T10 反AI味工程随笔",
}

FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif"

BG = "#0b0f17"
SURFACE = "#121826"
SURFACE_2 = "#182134"
BORDER = "#243047"
TEXT = "#e6edf7"
MUTED = "#8fa3bf"


def svg_header(width: int, height: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">',
        f"  <title>{escape(title)}</title>",
        "  <defs>",
        f'    <style>text {{ font-family: {FONT_STACK}; }}</style>',
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="14" fill="{BG}" stroke="{BORDER}" stroke-width="1"/>',
    ]


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def blend(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    r = round(r1 + (r2 - r1) * t)
    g = round(g1 + (g2 - g1) * t)
    b = round(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def generate_overall_summary(data: dict) -> str:
    w, h = 960, 440
    lines = svg_header(w, h, "四模型 20 评委盲评总览")
    overall = data["overall"]

    # Header
    lines.append(f'  <text x="32" y="42" fill="{TEXT}" font-size="20" font-weight="700">四模型综合战绩总览（20 评委 × 10 题 = 200 票）</text>')
    lines.append(f'  <text x="32" y="65" fill="{MUTED}" font-size="12.5">四选一匿名盲评 · 3 大阵营（Gemini ×10 / Astra 6.2 ×6 / Sol 6.2 ×4） · T7 含 1 票并列</text>')

    # Legend top-right
    lx = 520
    for key, label, color in MODELS:
        lines.append(f'  <rect x="{lx}" y="28" width="10" height="10" rx="2" fill="{color}"/>')
        lines.append(f'  <text x="{lx + 15}" y="37" fill="{TEXT}" font-size="11.5">{escape(label)}</text>')
        lx += 110

    # 4 metric cards in 2x2 grid
    metrics = [
        ("综合均分（满分 10）", "avg_score", 7.5, 9.2, lambda v: f"{v:.2f}"),
        ("盲评首票数（共 200 票）", "first_votes", 0, 90, lambda v: f"{int(v)} 票 ({v/2:.1f}%)"),
        ("Borda 排位总分（4/3/2/1 分制）", "borda", 350, 600, lambda v: f"{v:.0f} 分"),
        ("单题夺冠数（共 10 题）", "tasks_won", 0, 5, lambda v: f"{int(v)} / 10 题"),
    ]

    card_w, card_h = 440, 152
    positions = [(32, 88), (488, 88), (32, 260), (488, 260)]

    for (title, field, vmin, vmax, fmt), (cx, cy) in zip(metrics, positions):
        lines.append(f'  <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="10" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>')
        lines.append(f'  <text x="{cx + 18}" y="{cy + 27}" fill="{TEXT}" font-size="13.5" font-weight="600">{escape(title)}</text>')

        # Sort models by this metric descending
        ordered = sorted(MODELS, key=lambda m: overall[m[0]][field], reverse=True)
        bar_x = cx + 132
        bar_max_w = 195
        for idx, (mkey, mlabel, mcolor) in enumerate(ordered):
            val = overall[mkey][field]
            ry = cy + 48 + idx * 25
            ratio = (val - vmin) / (vmax - vmin) if vmax > vmin else 0
            bw = max(6, round(max(0.0, min(1.0, ratio)) * bar_max_w))
            lines.append(f'  <text x="{cx + 18}" y="{ry + 11}" fill="{TEXT if idx == 0 else MUTED}" font-size="12" font-weight="{"600" if idx == 0 else "400"}">{escape(mlabel)}</text>')
            lines.append(f'  <rect x="{bar_x}" y="{ry}" width="{bar_max_w}" height="14" rx="4" fill="{SURFACE_2}"/>')
            lines.append(f'  <rect x="{bar_x}" y="{ry}" width="{bw}" height="14" rx="4" fill="{mcolor}" fill-opacity="{"0.95" if idx == 0 else "0.75"}"/>')
            lines.append(f'  <text x="{bar_x + bar_max_w + 10}" y="{ry + 11}" fill="{TEXT if idx == 0 else MUTED}" font-size="11.5" font-weight="{"700" if idx == 0 else "500"}">{escape(fmt(val))}</text>')

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_task_heatmap(data: dict) -> str:
    w, h = 960, 560
    lines = svg_header(w, h, "10 道题四模型得分与首票热力矩阵")
    per_task = data["per_task"]

    lines.append(f'  <text x="32" y="40" fill="{TEXT}" font-size="20" font-weight="700">10 题分项得分与首票热力矩阵（T1–T10）</text>')
    lines.append(f'  <text x="32" y="62" fill="{MUTED}" font-size="12.5">每格显示 20 位评委均分与盲评首票数 · 高亮边框标注单题均分胜者（共 10 题：neon high 4 胜 / Astra 6.2 3 胜 / Astra 6.3 3 胜）</text>')

    # Column headers
    col_x = [210, 355, 500, 645]
    col_w = 135
    win_x = 795
    y0 = 86

    lines.append(f'  <text x="32" y="{y0 + 18}" fill="{MUTED}" font-size="12" font-weight="600">题目维度</text>')
    for idx, (mkey, mlabel, mcolor) in enumerate(MODELS):
        cx = col_x[idx] + col_w / 2
        lines.append(f'  <circle cx="{col_x[idx] + 16}" cy="{y0 + 14}" r="4.5" fill="{mcolor}"/>')
        lines.append(f'  <text x="{cx + 6}" y="{y0 + 18}" fill="{TEXT}" font-size="12.5" font-weight="600" text-anchor="middle">{escape(mlabel)}</text>')
    lines.append(f'  <text x="{win_x + 65}" y="{y0 + 18}" fill="{MUTED}" font-size="12" font-weight="600" text-anchor="middle">单题胜者</text>')

    row_h = 41
    start_y = 114
    for r, tid in enumerate([f"T{i}" for i in range(1, 11)]):
        ry = start_y + r * row_h
        tinfo = per_task[tid]
        winner = tinfo["task_winner"]
        # Row label
        lines.append(f'  <text x="32" y="{ry + 23}" fill="{TEXT}" font-size="12.5" font-weight="500">{escape(SHORT_TASK_NAMES[tid])}</text>')

        for idx, (mkey, mlabel, mcolor) in enumerate(MODELS):
            mdata = tinfo["models"][mkey]
            avg = mdata["avg_score"]
            fv = mdata["first_votes"]
            is_win = (mkey == winner)

            # Heat intensity based on score between 6.5 and 9.6
            intensity = (avg - 6.5) / (9.6 - 6.5)
            fill_bg = blend(SURFACE, mcolor, 0.08 + 0.30 * max(0.0, min(1.0, intensity)))
            stroke_c = mcolor if is_win else BORDER
            stroke_w = "1.8" if is_win else "1"

            lines.append(f'  <rect x="{col_x[idx]}" y="{ry + 2}" width="{col_w}" height="{row_h - 6}" rx="6" fill="{fill_bg}" stroke="{stroke_c}" stroke-width="{stroke_w}"/>')
            lines.append(f'  <text x="{col_x[idx] + 44}" y="{ry + 24}" fill="{TEXT}" font-size="13.5" font-weight="{"700" if is_win else "600"}" text-anchor="middle">{avg:.2f}</text>')
            fv_color = mcolor if fv >= 10 else MUTED
            lines.append(f'  <text x="{col_x[idx] + 104}" y="{ry + 24}" fill="{fv_color}" font-size="11.5" font-weight="{"700" if fv >= 10 else "400"}" text-anchor="middle">{fv} 首票</text>')

        # Winner badge
        wcolor = MODEL_COLOR[winner]
        wlabel = MODEL_LABEL[winner]
        lines.append(f'  <rect x="{win_x}" y="{ry + 6}" width="132" height="{row_h - 14}" rx="12" fill="{blend(SURFACE, wcolor, 0.22)}" stroke="{wcolor}" stroke-width="1"/>')
        lines.append(f'  <text x="{win_x + 66}" y="{ry + 23}" fill="{wcolor}" font-size="11.5" font-weight="700" text-anchor="middle">{escape(wlabel)}</text>')

    # Footer note
    lines.append(f'  <text x="32" y="544" fill="{MUTED}" font-size="11.5">注：颜色深浅对应均分高低（6.5–9.6 区间）；T7 含 1 票并列（sol-6.2-2 评委给出并列）；完整数据见 data/final_results_4way.json。</text>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_radar_profile(data: dict) -> str:
    w, h = 960, 560
    lines = svg_header(w, h, "四模型十维能力雷达图")
    per_task = data["per_task"]
    tids = [f"T{i}" for i in range(1, 11)]

    lines.append(f'  <text x="32" y="40" fill="{TEXT}" font-size="20" font-weight="700">四模型十维能力轮廓雷达图（T1–T10 均分）</text>')
    lines.append(f'  <text x="32" y="62" fill="{MUTED}" font-size="12.5">径向刻度 6.0 → 10.0 分 · 直观呈现“六边形均衡（neon high / Astra 6.2）”与“极致偏科（Astra 6.3）”的形态差异</text>')

    cx, cy = 295, 315
    radius = 185
    min_s, max_s = 6.0, 10.0

    def pt(axis_idx: int, score: float) -> tuple[float, float]:
        angle = -math.pi / 2 + (2 * math.pi * axis_idx / len(tids))
        r = max(0.0, min(1.0, (score - min_s) / (max_s - min_s))) * radius
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    # Concentric grid polygons
    for ring_s in [6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0]:
        pts = " ".join(f"{pt(i, ring_s)[0]:.1f},{pt(i, ring_s)[1]:.1f}" for i in range(len(tids)))
        is_major = ring_s in (7.0, 8.0, 9.0, 10.0)
        lines.append(f'  <polygon points="{pts}" fill="none" stroke="{BORDER}" stroke-width="{"1.2" if is_major else "0.6"}" stroke-dasharray="{"none" if is_major else "3,3"}"/>')
        if is_major:
            lx, ly = pt(0, ring_s)
            lines.append(f'  <text x="{lx + 6:.1f}" y="{ly + 4:.1f}" fill="{MUTED}" font-size="10">{ring_s:.0f}</text>')

    # Axis lines and labels
    for i, tid in enumerate(tids):
        ex, ey = pt(i, 10.0)
        lines.append(f'  <line x1="{cx}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{BORDER}" stroke-width="0.9"/>')
        angle = -math.pi / 2 + (2 * math.pi * i / len(tids))
        lx = cx + (radius + 26) * math.cos(angle)
        ly = cy + (radius + 20) * math.sin(angle) + 4
        anchor = "middle"
        if math.cos(angle) > 0.25:
            anchor = "start"
        elif math.cos(angle) < -0.25:
            anchor = "end"
        lines.append(f'  <text x="{lx:.1f}" y="{ly:.1f}" fill="{TEXT}" font-size="11.5" font-weight="600" text-anchor="{anchor}">{escape(SHORT_TASK_NAMES[tid])}</text>')

    # Model polygons (draw neon-task first, then astra-6.3, astra-6.2, neon-high on top)
    draw_order = ["neon-task", "astra-6.3-xhigh", "astra-6.2-ultra", "neon-high"]
    for mkey in draw_order:
        mcolor = MODEL_COLOR[mkey]
        coords = [pt(i, per_task[tid]["models"][mkey]["avg_score"]) for i, tid in enumerate(tids)]
        pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
        lines.append(f'  <polygon points="{pts_str}" fill="{mcolor}" fill-opacity="0.11" stroke="{mcolor}" stroke-width="2.2"/>')
        for x, y in coords:
            lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{mcolor}"/>')

    # Right panel: Model profile cards
    px, pw = 570, 358
    py = 96
    card_h = 102
    for idx, (mkey, mlabel, mcolor) in enumerate(MODELS):
        cy_card = py + idx * (card_h + 12)
        scores = [(tid, per_task[tid]["models"][mkey]["avg_score"]) for tid in tids]
        scores_sorted = sorted(scores, key=lambda x: x[1], reverse=True)
        top2 = scores_sorted[:2]
        low1 = scores_sorted[-1]
        ov = data["overall"][mkey]
        spread = top2[0][1] - low1[1]

        lines.append(f'  <rect x="{px}" y="{cy_card}" width="{pw}" height="{card_h}" rx="10" fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>')
        lines.append(f'  <rect x="{px}" y="{cy_card}" width="4" height="{card_h}" rx="2" fill="{mcolor}"/>')
        lines.append(f'  <text x="{px + 16}" y="{cy_card + 24}" fill="{TEXT}" font-size="14" font-weight="700">{escape(mlabel)}</text>')
        lines.append(f'  <text x="{px + pw - 14}" y="{cy_card + 24}" fill="{mcolor}" font-size="13" font-weight="700" text-anchor="end">均分 {ov["avg_score"]:.2f} · 极差 {spread:.2f}</text>')
        top_txt = " / ".join(f"{SHORT_TASK_NAMES[t]} ({s:.2f})" for t, s in top2)
        low_txt = f"{SHORT_TASK_NAMES[low1[0]]} ({low1[1]:.2f})"
        lines.append(f'  <text x="{px + 16}" y="{cy_card + 50}" fill="{MUTED}" font-size="11.5">最强项：<tspan fill="{TEXT}">{escape(top_txt)}</tspan></text>')
        lines.append(f'  <text x="{px + 16}" y="{cy_card + 72}" fill="{MUTED}" font-size="11.5">最弱项：<tspan fill="{TEXT}">{escape(low_txt)}</tspan></text>')
        lines.append(f'  <text x="{px + 16}" y="{cy_card + 91}" fill="{MUTED}" font-size="11">首票 {ov["first_votes"]} 票 · Borda {ov["borda"]:.0f} · 夺冠 {ov["tasks_won"]} 题</text>')

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def generate_judge_camp_bias(data: dict) -> str:
    w, h = 960, 500
    lines = svg_header(w, h, "三大评委阵营偏好与独立第三方交叉验证")
    per_task = data["per_task"]

    def camp_of(jid: str) -> str:
        if jid.startswith("astra"):
            return "astra"
        if jid.startswith("sol"):
            return "sol"
        return "gemini"

    camps = ["gemini", "astra", "sol"]
    camp_stats = {
        c: {m: {"sum": 0.0, "n": 0, "first": 0} for m, _, _ in MODELS}
        for c in camps
    }
    camp_nontie = {c: 0 for c in camps}

    for tid, tinfo in per_task.items():
        for jid, jd in tinfo["judge_details"].items():
            c = camp_of(jid)
            wm = jd["winner_model"]
            if wm in camp_stats[c]:
                camp_stats[c][wm]["first"] += 1
                camp_nontie[c] += 1
            for m, _, _ in MODELS:
                camp_stats[c][m]["sum"] += jd["scores"][m]
                camp_stats[c][m]["n"] += 1

    # Build 4 perspectives: gemini, astra, sol, equal-weight
    perspectives = []
    camp_titles = {
        "gemini": ("Gemini 系评委", "10 评委 · 100 票"),
        "astra": ("Astra 6.2 评委", "6 评委 · 60 票"),
        "sol": ("独立第三方 Sol 6.2", "4 评委 · 39 有效票"),
    }
    for c in camps:
        t, sub = camp_titles[c]
        perspectives.append({
            "title": t,
            "sub": sub,
            "rates": {m: (camp_stats[c][m]["first"] / camp_nontie[c] * 100.0) for m, _, _ in MODELS},
            "avgs": {m: (camp_stats[c][m]["sum"] / camp_stats[c][m]["n"]) for m, _, _ in MODELS},
        })

    # Equal weight (1/3 each)
    eq_rates = {}
    eq_avgs = {}
    for m, _, _ in MODELS:
        eq_rates[m] = sum(p["rates"][m] for p in perspectives) / 3.0
        eq_avgs[m] = sum(p["avgs"][m] for p in perspectives) / 3.0
    perspectives.append({
        "title": "三阵营等权（各 1/3）",
        "sub": "消除阵营人数差异",
        "rates": eq_rates,
        "avgs": eq_avgs,
    })

    lines.append(f'  <text x="32" y="40" fill="{TEXT}" font-size="20" font-weight="700">三大评委阵营偏好与独立第三方（Sol 6.2）交叉验证</text>')
    lines.append(f'  <text x="32" y="62" fill="{MUTED}" font-size="12.5">柱高 = 阵营内盲评首票占比（%）；底部数字 = 阵营内 10 题均分。Gemini / Astra 均存在自家偏好，独立第三方与三阵营等权收敛一致。</text>')

    # Legend
    lx = 32
    for mkey, mlabel, mcolor in MODELS:
        lines.append(f'  <rect x="{lx}" y="78" width="11" height="11" rx="2.5" fill="{mcolor}"/>')
        lines.append(f'  <text x="{lx + 16}" y="88" fill="{TEXT}" font-size="12">{escape(mlabel)}</text>')
        lx += 130

    # Chart area
    chart_x, chart_y = 66, 112
    chart_w, chart_h = 860, 220
    max_pct = 60.0

    # Horizontal gridlines
    for pct in [0, 15, 30, 45, 60]:
        gy = chart_y + chart_h - (pct / max_pct) * chart_h
        lines.append(f'  <line x1="{chart_x}" y1="{gy:.1f}" x2="{chart_x + chart_w}" y2="{gy:.1f}" stroke="{BORDER}" stroke-width="{"1.2" if pct == 0 else "0.7"}" stroke-dasharray="{"none" if pct == 0 else "4,4"}"/>')
        lines.append(f'  <text x="{chart_x - 10}" y="{gy + 4:.1f}" fill="{MUTED}" font-size="11" text-anchor="end">{pct}%</text>')

    group_w = chart_w / len(perspectives)
    bar_w = 34
    bar_gap = 8
    total_bars_w = len(MODELS) * bar_w + (len(MODELS) - 1) * bar_gap

    for g_idx, p in enumerate(perspectives):
        gx_center = chart_x + group_w * (g_idx + 0.5)
        bx0 = gx_center - total_bars_w / 2

        # Highlight Sol 6.2 & Equal-weight panels subtly
        if g_idx >= 2:
            lines.append(f'  <rect x="{gx_center - group_w/2 + 8:.1f}" y="{chart_y - 4}" width="{group_w - 16:.1f}" height="{chart_h + 148}" rx="10" fill="{SURFACE}" fill-opacity="0.55" stroke="{BORDER}" stroke-width="0.8"/>')

        for m_idx, (mkey, mlabel, mcolor) in enumerate(MODELS):
            rate = p["rates"][mkey]
            bh = (min(rate, max_pct) / max_pct) * chart_h
            bx = bx0 + m_idx * (bar_w + bar_gap)
            by = chart_y + chart_h - bh
            lines.append(f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{max(2.0, bh):.1f}" rx="4" fill="{mcolor}" fill-opacity="0.9"/>')
            lines.append(f'  <text x="{bx + bar_w/2:.1f}" y="{by - 6:.1f}" fill="{TEXT}" font-size="10.5" font-weight="600" text-anchor="middle">{rate:.1f}%</text>')

        # Group titles below x-axis
        lines.append(f'  <text x="{gx_center:.1f}" y="{chart_y + chart_h + 24}" fill="{TEXT}" font-size="13" font-weight="700" text-anchor="middle">{escape(p["title"])}</text>')
        lines.append(f'  <text x="{gx_center:.1f}" y="{chart_y + chart_h + 41}" fill="{MUTED}" font-size="11" text-anchor="middle">{escape(p["sub"])}</text>')

        # Per-model avg score mini-list
        for m_idx, (mkey, mlabel, mcolor) in enumerate(MODELS):
            ay = chart_y + chart_h + 62 + m_idx * 18
            lines.append(f'  <circle cx="{gx_center - 68:.1f}" cy="{ay - 4}" r="3.5" fill="{mcolor}"/>')
            lines.append(f'  <text x="{gx_center - 58:.1f}" y="{ay}" fill="{MUTED}" font-size="11">{escape(mlabel)}</text>')
            lines.append(f'  <text x="{gx_center + 72:.1f}" y="{ay}" fill="{TEXT}" font-size="11.5" font-weight="600" text-anchor="end">{p["avgs"][mkey]:.2f}</text>')

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    outputs = {
        "overall-summary.svg": generate_overall_summary(data),
        "task-heatmap.svg": generate_task_heatmap(data),
        "radar-profile.svg": generate_radar_profile(data),
        "judge-camp-bias.svg": generate_judge_camp_bias(data),
    }

    for name, content in outputs.items():
        path = CHARTS_DIR / name
        path.write_text(content, encoding="utf-8")
        # Validate XML well-formedness
        ET.fromstring(content)
        print(f"  [OK] charts/{name} ({len(content.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
