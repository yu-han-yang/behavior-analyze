from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


SOURCE_ROOT = Path("/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing")
BEHAVIORS = SOURCE_ROOT / "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml"
SUMMARY = SOURCE_ROOT / "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md"
OUTPUT = Path("/Users/yangyuhan/behavior-analyze/familie-ba-sak/reports/tiltaksgjennomforing-business-behavior-summary.docx")

FONT = "Arial Unicode MS"
NAVY = "1F4E78"
PALE_BLUE = "EAF1F8"
PALE_GRAY = "F5F6F7"
LINE = "D9D9D9"
TEXT = "222222"
MUTED = "666666"


def load_yaml_via_ruby(path: Path) -> dict:
    ruby = "require 'yaml'; require 'json'; puts JSON.generate(YAML.load_file(ARGV[0]))"
    raw = subprocess.check_output(["ruby", "-e", ruby, str(path)], text=True)
    return json.loads(raw)


def set_run_font(run, size=None, bold=None, color=None, italic=None):
    run.font.name = FONT
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT)
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), FONT)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), FONT)
    run._element.get_or_add_rPr().rFonts.set(qn("w:cs"), FONT)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def set_style_font(style, size=None, bold=None, color=None):
    style.font.name = FONT
    r_pr = style._element.get_or_add_rPr()
    r_fonts = r_pr.get_or_add_rFonts()
    for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        r_fonts.set(qn(key), FONT)
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color:
        style.font.color.rgb = RGBColor.from_string(color)


def remove_paragraph_border(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.find(qn("w:pBdr"))
    if p_bdr is not None:
        p_pr.remove(p_bdr)


def style_paragraph(paragraph, font_size=10.5, color=TEXT, line_spacing=1.25, space_after=5):
    paragraph.paragraph_format.line_spacing = line_spacing
    paragraph.paragraph_format.space_after = Pt(space_after)
    for run in paragraph.runs:
        set_run_font(run, font_size, color=color)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_border(cell, color=LINE, size="6"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:color"), color)


def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn("w:" + margin))
        if node is None:
            node = OxmlElement("w:" + margin)
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_repeat_table_header(row):
    repeat_table_header(row)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    set_run_font(run, 9, color=MUTED)


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.68)
    section.right_margin = Inches(0.68)
    section.header_distance = Inches(0.3)
    section.footer_distance = Inches(0.35)

    normal = doc.styles["Normal"]
    set_style_font(normal, 10.5, color=TEXT)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(5)

    title = doc.styles["Title"]
    set_style_font(title, 25, bold=True, color="000000")
    title.paragraph_format.space_after = Pt(10)
    title_p_pr = title._element.get_or_add_pPr()
    title_p_bdr = title_p_pr.find(qn("w:pBdr"))
    if title_p_bdr is not None:
        title_p_pr.remove(title_p_bdr)

    for style_name, size, before, after in (
        ("Heading 1", 17, 16, 7),
        ("Heading 2", 13.5, 12, 5),
        ("Heading 3", 11.5, 8, 4),
    ):
        style = doc.styles[style_name]
        set_style_font(style, size, bold=True, color="000000")
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    header = section.header.paragraphs[0]
    header.text = "tiltaksgjennomforing-api  Business Behavior 汇总"
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in header.runs:
        set_run_font(run, 8.5, color=MUTED)
    add_page_number(section.footer.paragraphs[0])


def add_body_paragraph(doc, text_value, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead and text_value.startswith(bold_lead):
        first = p.add_run(bold_lead)
        set_run_font(first, 10.5, bold=True, color=TEXT)
        rest = p.add_run(text_value[len(bold_lead):])
        set_run_font(rest, 10.5, color=TEXT)
    else:
        run = p.add_run(text_value)
        set_run_font(run, 10.5, color=TEXT)
    style_paragraph(p)
    return p


def add_bullet(doc, text_value, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.left_indent = Inches(0.18 + level * 0.2)
    p.paragraph_format.first_line_indent = Inches(-0.12)
    run = p.add_run(text_value)
    set_run_font(run, 10.5, color=TEXT)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.2
    return p


def add_simple_table(doc, headers, rows, widths, header_fill=NAVY, font_size=9.5, center_columns=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    center_columns = set(center_columns or [])
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for idx, (cell, header, width) in enumerate(zip(hdr.cells, headers, widths)):
        cell.width = Inches(width)
        set_cell_shading(cell, header_fill)
        set_cell_border(cell)
        set_cell_margins(cell, top=100, bottom=100, start=90, end=90)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if idx in center_columns else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(str(header))
        set_run_font(r, font_size, bold=True, color="FFFFFF")
        p.paragraph_format.space_after = Pt(0)
    for row_idx, row in enumerate(rows):
        cells = table.add_row().cells
        for col_idx, (cell, value, width) in enumerate(zip(cells, row, widths)):
            cell.width = Inches(width)
            set_cell_border(cell)
            set_cell_margins(cell, top=90, bottom=90, start=90, end=90)
            if row_idx % 2 == 1:
                set_cell_shading(cell, PALE_BLUE)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx in center_columns else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(value))
            set_run_font(r, font_size, color=TEXT)
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.space_after = Pt(0)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def parse_summary_metrics(summary_text):
    patterns = {
        "behavior_count": r"重构后 Behavior 总数：(\d+)",
        "operation_count": r"operation 数量（HTTP 路由）：(\d+)",
        "included_records": r"INCLUDED Endpoint 记录：(\d+)",
        "supporting_read": r"SUPPORTING_READ Endpoint：(\d+)",
        "not_assembled": r"NOT_ASSEMBLED Endpoint：(\d+)",
        "total_endpoints": r"已处置 Endpoint：(\d+) /",
    }
    result = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, summary_text)
        result[key] = int(match.group(1)) if match else None
    return result


data = load_yaml_via_ruby(BEHAVIORS)
behaviors = data.get("behaviors", [])
summary_text = SUMMARY.read_text(encoding="utf-8")
metrics = parse_summary_metrics(summary_text)

items = []
scenario_outcome_counts = Counter()
behavior_outcome_counts = Counter()
for idx, behavior in enumerate(behaviors, 1):
    operations = behavior.get("operations", [])
    scenarios = [s for op in operations for s in op.get("scenarios", [])]
    outcomes = sorted({s.get("outcome") for s in scenarios if s.get("outcome")})
    for scenario in scenarios:
        if scenario.get("outcome"):
            scenario_outcome_counts[scenario["outcome"]] += 1
    for outcome in outcomes:
        behavior_outcome_counts[outcome] += 1
    items.append(
        {
            "no": idx,
            "name": behavior.get("name", ""),
            "goal": behavior.get("goal", ""),
            "lifecycle": (behavior.get("lifecycle") or {}).get("pattern", ""),
            "operations": len(operations),
            "scenarios": len(scenarios),
            "outcomes": outcomes,
            "objects": behavior.get("involvedObjects", []),
        }
    )

categories = [
    {
        "name": "协议创建与查询",
        "ids": range(1, 7),
        "description": "覆盖协议创建、角色范围内的查询、保存搜索、待决定列表、PDF 生成和雇主账户查询。",
    },
    {
        "name": "协议编辑与审批",
        "ids": range(7, 15),
        "description": "覆盖协议内容更新、参与方批准、指导员代批、撤销批准、日期调整以及补贴计算变更。",
    },
    {
        "name": "补贴期与协议生命周期",
        "ids": range(15, 25),
        "description": "覆盖补贴期决定、协议注销和删除、分享与接管、迁移日期、补录许可、成本单位和权威资料刷新。",
    },
    {
        "name": "身份通知与归档",
        "ids": range(25, 29),
        "description": "覆盖登录用户业务身份、企业资料、业务通知和协议版本归档。",
    },
    {
        "name": "管理修复与消息重放",
        "ids": range(29, 35),
        "description": "覆盖补贴计算修复、补贴期修复、异常扫描，以及协议、补贴期和数据仓库消息的重发或重放。",
    },
]

doc = Document()
configure_document(doc)

# Cover and opening summary
title_paragraph = doc.add_paragraph("Tiltaksgjennomforing Business Behavior 汇总", style="Title")
remove_paragraph_border(title_paragraph)
subtitle = doc.add_paragraph()
subtitle_run = subtitle.add_run("基于最新 Endpoint 事实卡组装结果")
set_run_font(subtitle_run, 13, color=MUTED)
subtitle.paragraph_format.space_after = Pt(18)

source_mtime = datetime.fromtimestamp(BEHAVIORS.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
meta = doc.add_paragraph()
meta.add_run(f"服务：tiltaksgjennomforing-api\n")
meta.add_run(f"Behavior 源文件更新时间：{source_mtime}\n")
meta.add_run(f"汇总日期：{date.today().isoformat()}")
for run in meta.runs:
    set_run_font(run, 9.5, color=MUTED)
meta.paragraph_format.space_after = Pt(18)

opening = (
    "当前组装结果包含 34 个 Business Behavior。它们描述了 tiltaksgjennomforing-api 对劳动市场措施协议的主要处理能力，"
    "包括协议创建和查询、内容维护与审批、补贴期处理、通知与归档，以及管理员修复和消息重放。"
    "这些 Behavior 由 72 个 HTTP Operation 组成，并细化为 142 个 Scenario。"
)
add_body_paragraph(doc, opening)

metric_rows = [
    ["Behavior", len(items), "当前组装的业务行为"],
    ["HTTP Operation", sum(x["operations"] for x in items), "纳入 Behavior 的路由操作"],
    ["Scenario", sum(x["scenarios"] for x in items), "成功、失败、无变化和部分失败分支"],
    ["Endpoint", metrics.get("total_endpoints") or 83, "Endpoint 事实卡已全部处置"],
]
add_simple_table(doc, ["指标", "数量", "说明"], metric_rows, [1.55, 0.7, 4.8], font_size=10, center_columns=[1])

doc.add_page_break()

# 1 Service overview
doc.add_heading("一 服务概述", level=1)
add_body_paragraph(
    doc,
    "tiltaksgjennomforing-api 支持劳动市场措施协议从创建到结束的业务流程。雇主或 NAV 指导员可以创建协议，"
    "参与人、雇主、导师和指导员完成相应批准，决定人处理需要审批的补贴期。服务还负责维护协议内容版本、"
    "计算和调整补贴期、控制角色访问、生成协议文档、处理业务通知，并向归档和数据共享链路提供数据。",
)

doc.add_heading("主要业务对象", level=2)
for item in [
    "Avtale 和 AvtaleInnhold 表示协议及其版本化业务内容。",
    "TilskuddPeriode 表示工资补贴等措施对应的补贴期间及其决定状态。",
    "Varsel、Sms、Journalpost 和消息实体表示通知、短信、归档关联和异步数据共享结果。",
    "FilterSok、ArenaRyddeAvtale 等对象支持保存搜索与历史系统迁移场景。",
]:
    add_bullet(doc, item)

doc.add_heading("参与角色", level=2)
add_body_paragraph(
    doc,
    "服务围绕雇主、参与人、导师、NAV 指导员和决定人组织权限与业务操作。内部归档调用方和管理员入口承担归档关联、数据修复和消息重放等支持职责。",
)

doc.add_heading("主要外部关系", level=2)
integration_rows = [
    ["身份和授权", "Altinn、Axsys、ABAC、Poao", "建立角色范围并校验协议访问权限"],
    ["人员和组织资料", "PDL、Ereg、Norg2、Veilarb Arena", "补齐人员、企业、单位和跟进状态"],
    ["文档和通知", "Dokgen、通知服务、短信、账户登记", "生成 PDF、发送业务提醒并查询雇主账户"],
    ["事件和数据共享", "Kafka、DVH", "发布协议、补贴期和数据仓库消息"],
]
add_simple_table(doc, ["关系类型", "系统", "用途"], integration_rows, [1.35, 2.15, 3.55], font_size=9.8)

# 2 Coverage
doc.add_heading("二 组装范围", level=1)
coverage_rows = [
    ["Endpoint 总数", metrics.get("total_endpoints") or 83, "事实卡已全部处置"],
    ["纳入 Behavior 的 Endpoint 记录", metrics.get("included_records") or 71, "一个记录包含兼容路由时可形成多个 Operation"],
    ["HTTP Operation", metrics.get("operation_count") or 72, "每个 Operation 绑定一个 Endpoint"],
    ["Supporting Read", metrics.get("supporting_read") or 3, "为其他行为提供查询或判断，不独立组装"],
    ["Not Assembled", metrics.get("not_assembled") or 9, "技术、健康检查、代码表或开发辅助接口"],
]
add_simple_table(doc, ["项目", "数量", "说明"], coverage_rows, [2.25, 0.7, 4.1], font_size=9.8, center_columns=[1])

doc.add_heading("Scenario 结果分布", level=2)
outcome_labels = {
    "SUCCESS": "完成预期业务目标",
    "BUSINESS_FAILURE": "业务条件或权限不满足",
    "PARTIAL_FAILURE": "本地和外部效果只完成一部分",
    "NO_CHANGE": "预览、无匹配对象或无需修改",
    "TECHNICAL_FAILURE": "依赖调用或技术处理失败",
}
outcome_order = ["SUCCESS", "BUSINESS_FAILURE", "PARTIAL_FAILURE", "NO_CHANGE", "TECHNICAL_FAILURE"]
outcome_rows = [
    [key, scenario_outcome_counts[key], behavior_outcome_counts[key], outcome_labels[key]] for key in outcome_order
]
add_simple_table(doc, ["Outcome", "Scenario", "涉及 Behavior", "含义"], outcome_rows, [1.45, 0.75, 1.0, 3.85], font_size=9.6, center_columns=[1, 2])

# 3 Classification
doc.add_heading("三 Behavior 分类", level=1)
category_rows = []
for cat in categories:
    selected = [x for x in items if x["no"] in cat["ids"]]
    category_rows.append(
        [cat["name"], len(selected), sum(x["operations"] for x in selected), cat["description"]]
    )
add_simple_table(doc, ["分类", "Behavior", "Operation", "说明"], category_rows, [1.75, 0.75, 0.8, 3.75], font_size=9.6, center_columns=[1, 2])

# 4 Full catalog
doc.add_heading("四 Behavior 完整清单", level=1)
add_body_paragraph(
    doc,
    "下表按业务能力分组列出全部 34 个 Behavior。入口数量指 Behavior 中独立 Operation 的数量，场景数量指这些 Operation 下声明的 Scenario 总数。",
)

for cat in categories:
    doc.add_heading(cat["name"], level=2)
    add_body_paragraph(doc, cat["description"])
    selected = [x for x in items if x["no"] in cat["ids"]]
    rows = [
        [
            x["no"],
            x["name"],
            x["goal"],
            x["lifecycle"],
            f'{x["operations"]} / {x["scenarios"]}',
        ]
        for x in selected
    ]
    add_simple_table(
        doc,
        ["序号", "Behavior", "目标", "Lifecycle", "入口 场景"],
        rows,
        [0.42, 1.28, 3.05, 1.45, 0.82],
        font_size=9.2,
        center_columns=[0, 4],
    )

# 5 Reading notes
doc.add_heading("五 模型阅读说明", level=1)
doc.add_heading("入口关系", level=2)
for item in [
    "A → B 表示事实卡支持该调用顺序。",
    "A | B 表示替代入口，不表示 A 必须先于 B。",
    "问号表示可选步骤，星号表示该操作可以重复发生。",
    "INDEPENDENT 表示多个入口服务于同一业务能力，但没有固定顺序。",
]:
    add_bullet(doc, item)

doc.add_heading("步骤和效果", level=2)
add_body_paragraph(
    doc,
    "每个 Operation 只绑定一个 Endpoint。Scenario 记录该入口的条件和结果，Flow Step 按执行顺序描述动作。"
    "状态变化、同步外部调用、异步后续和失败结果均放在触发它们的步骤中，因此可以直接判断哪个入口和哪个步骤产生了具体效果。",
)

doc.add_heading("当前边界", level=2)
add_body_paragraph(
    doc,
    "当前版本是基于 Endpoint 事实卡形成的组装结果。31 个 Behavior 仍受到 NEEDS_REVIEW 项影响，主要涉及缓存和 fallback、"
    "运行时 Feature 配置、事务边界、未等待的异步任务、消息最终送达、幂等和补偿。"
    "这些不确定项不会改变已经确认的入口和本地业务步骤，但会影响失败传播、最终一致性和部分成功的判定。",
)

doc.add_heading("未独立组装的 Endpoint", level=2)
add_body_paragraph(
    doc,
    "3 个 Supporting Read Endpoint 只为其他业务流程提供导航或校验信息。9 个 Not Assembled Endpoint 属于 Feature Toggle 查询、健康检查、"
    "内部开发辅助接口或静态代码表查询，因此没有形成独立 Business Behavior。",
)

# Sources
doc.add_heading("六 数据来源", level=1)
sources = [
    "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml",
    "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md",
    "ground-truth/projects/tiltaksgjennomforing/endpoint-facts/index.yaml",
    "src/main/resources/config/application.yaml",
]
for source in sources:
    p = doc.add_paragraph()
    r = p.add_run(source)
    set_run_font(r, 9.5, color=MUTED)
    p.paragraph_format.space_after = Pt(3)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUTPUT)
print(OUTPUT)
