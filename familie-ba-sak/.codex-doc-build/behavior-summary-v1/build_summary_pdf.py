from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    LongTable,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


SOURCE_ROOT = Path("/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing")
BEHAVIORS = SOURCE_ROOT / "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml"
SUMMARY = SOURCE_ROOT / "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md"
OUTPUT = Path("/Users/yangyuhan/behavior-analyze/familie-ba-sak/output/pdf/tiltaksgjennomforing-business-behavior-summary.pdf")
FONT_PATH = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT = "ArialUnicode"

NAVY = colors.HexColor("#1F4E78")
PALE_BLUE = colors.HexColor("#EAF1F8")
PALE_GRAY = colors.HexColor("#F4F6F8")
TEXT = colors.HexColor("#222222")
MUTED = colors.HexColor("#666666")
LINE = colors.HexColor("#D7DCE1")


def load_yaml_via_ruby(path: Path) -> dict:
    ruby = "require 'yaml'; require 'json'; puts JSON.generate(YAML.load_file(ARGV[0]))"
    raw = subprocess.check_output(["ruby", "-e", ruby, str(path)], text=True)
    return json.loads(raw)


def parse_metrics(text: str) -> dict[str, int | None]:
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
        match = re.search(pattern, text)
        result[key] = int(match.group(1)) if match else None
    return result


pdfmetrics.registerFont(TTFont(FONT, FONT_PATH))
pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT, italic=FONT, boldItalic=FONT)

styles = getSampleStyleSheet()
title_style = ParagraphStyle(
    "TitleCN", parent=styles["Title"], fontName=FONT, fontSize=24, leading=31,
    textColor=colors.black, alignment=TA_LEFT, spaceAfter=8 * mm,
)
subtitle_style = ParagraphStyle(
    "SubtitleCN", parent=styles["Normal"], fontName=FONT, fontSize=11.5, leading=17,
    textColor=MUTED, spaceAfter=6 * mm,
)
h1 = ParagraphStyle(
    "H1CN", parent=styles["Heading1"], fontName=FONT, fontSize=16, leading=22,
    textColor=colors.black, spaceBefore=4 * mm, spaceAfter=3 * mm, keepWithNext=True,
)
h2 = ParagraphStyle(
    "H2CN", parent=styles["Heading2"], fontName=FONT, fontSize=12, leading=17,
    textColor=colors.black, spaceBefore=3 * mm, spaceAfter=2 * mm, keepWithNext=True,
)
body = ParagraphStyle(
    "BodyCN", parent=styles["BodyText"], fontName=FONT, fontSize=9.5, leading=15,
    textColor=TEXT, wordWrap="CJK", spaceAfter=2.5 * mm,
)
small = ParagraphStyle(
    "SmallCN", parent=body, fontSize=8.1, leading=11.2, spaceAfter=0,
)
small_center = ParagraphStyle(
    "SmallCenterCN", parent=small, alignment=1,
)
small_white = ParagraphStyle(
    "SmallWhiteCN", parent=small, textColor=colors.white,
)
note = ParagraphStyle(
    "NoteCN", parent=body, fontSize=8.5, leading=13, textColor=MUTED,
)
bullet = ParagraphStyle(
    "BulletCN", parent=body, leftIndent=5 * mm, firstLineIndent=-3.5 * mm,
    bulletIndent=0, spaceAfter=1.5 * mm,
)


def p(text: object, style=body) -> Paragraph:
    value = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(value, style)


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, A4[1] - 12 * mm, "tiltaksgjennomforing-api  Business Behavior 汇总")
    canvas.drawRightString(A4[0] - doc.rightMargin, 10 * mm, str(doc.page))
    canvas.restoreState()


def make_table(headers, rows, widths, font_size=8.1, center_cols=()):
    header_style = ParagraphStyle("HeaderCell", parent=small_white, fontSize=font_size, leading=font_size + 3)
    cell_style = ParagraphStyle("Cell", parent=small, fontSize=font_size, leading=font_size + 3)
    center_style = ParagraphStyle("CellCenter", parent=cell_style, alignment=1)
    data = [[p(v, header_style) for v in headers]]
    for row in rows:
        data.append([p(v, center_style if idx in center_cols else cell_style) for idx, v in enumerate(row)])
    table = LongTable(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.45, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    for row_idx in range(2, len(data), 2):
        commands.append(("BACKGROUND", (0, row_idx), (-1, row_idx), PALE_BLUE))
    table.setStyle(TableStyle(commands))
    return table


data = load_yaml_via_ruby(BEHAVIORS)
behaviors = data.get("behaviors", [])
summary_text = SUMMARY.read_text(encoding="utf-8")
metrics = parse_metrics(summary_text)

items = []
scenario_outcomes = Counter()
behavior_outcomes = Counter()
for idx, behavior_item in enumerate(behaviors, 1):
    operations = behavior_item.get("operations", [])
    scenarios = [scenario for operation in operations for scenario in operation.get("scenarios", [])]
    outcomes = sorted({scenario.get("outcome") for scenario in scenarios if scenario.get("outcome")})
    scenario_outcomes.update(scenario.get("outcome") for scenario in scenarios if scenario.get("outcome"))
    behavior_outcomes.update(outcomes)
    items.append({
        "no": idx,
        "name": behavior_item.get("name", ""),
        "goal": behavior_item.get("goal", ""),
        "operations": len(operations),
        "scenarios": len(scenarios),
    })

categories = [
    ("协议创建与查询", range(1, 7), "协议创建、角色范围查询、保存搜索、待决定列表、PDF 生成和雇主账户查询。"),
    ("协议编辑与审批", range(7, 15), "协议内容更新、参与方批准、指导员代批、撤销批准、日期调整以及补贴计算变更。"),
    ("补贴期与协议生命周期", range(15, 25), "补贴期决定、协议注销和删除、分享与接管、迁移日期、补录许可、成本单位和权威资料刷新。"),
    ("身份、通知与归档", range(25, 29), "登录用户业务身份、企业资料、业务通知和协议版本归档。"),
    ("管理修复与消息重放", range(29, 35), "补贴计算修复、补贴期修复、异常扫描，以及协议、补贴期和数据仓库消息重发。"),
]

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc = BaseDocTemplate(
    str(OUTPUT), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
    topMargin=20 * mm, bottomMargin=16 * mm, title="Tiltaksgjennomforing Business Behavior 汇总",
    author="Codex",
)
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates([PageTemplate(id="content", frames=[frame], onPage=header_footer)])

story = []
story.append(Spacer(1, 5 * mm))
story.append(Paragraph("Tiltaksgjennomforing Business Behavior 汇总", title_style))
story.append(Paragraph("基于最新 Endpoint 事实卡组装结果", subtitle_style))
source_mtime = datetime.fromtimestamp(BEHAVIORS.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
story.append(Paragraph(
    f"服务：tiltaksgjennomforing-api<br/>Behavior 源文件更新时间：{source_mtime}<br/>汇总日期：{date.today().isoformat()}",
    note,
))
story.append(Spacer(1, 4 * mm))
story.append(p(
    "当前组装结果包含 34 个 Business Behavior。它们描述了 tiltaksgjennomforing-api 对劳动市场措施协议的主要处理能力，"
    "包括协议创建和查询、内容维护与审批、补贴期处理、通知与归档，以及管理员修复和消息重放。"
    "这些 Behavior 由 72 个 HTTP Operation 组成，并细化为 142 个 Scenario。"
))
summary_rows = [
    ["Behavior", len(items), "当前组装的业务行为"],
    ["HTTP Operation", sum(x["operations"] for x in items), "纳入 Behavior 的路由操作"],
    ["Scenario", sum(x["scenarios"] for x in items), "成功、失败、无变化和部分失败分支"],
    ["Endpoint", metrics.get("total_endpoints") or 83, "Endpoint 事实卡已全部处置"],
]
story.append(make_table(["指标", "数量", "说明"], summary_rows, [38 * mm, 20 * mm, 105 * mm], 9, center_cols=(1,)))

story.append(PageBreak())
story.append(Paragraph("一 服务概述", h1))
story.append(p(
    "tiltaksgjennomforing-api 支持劳动市场措施协议从创建到结束的业务流程。雇主或 NAV 指导员可以创建协议，"
    "参与人、雇主、导师和指导员完成相应批准，决定人处理需要审批的补贴期。服务还负责维护协议内容版本、"
    "计算和调整补贴期、控制角色访问、生成协议文档、处理业务通知，并向归档和数据共享链路提供数据。"
))
story.append(Paragraph("主要业务对象", h2))
for text in [
    "Avtale 和 AvtaleInnhold：协议及其版本化业务内容。",
    "TilskuddPeriode：工资补贴等措施对应的补贴期间及其决定状态。",
    "Varsel、Sms、Journalpost 和消息实体：通知、短信、归档关联和异步数据共享结果。",
    "FilterSok、ArenaRyddeAvtale：保存搜索与历史系统迁移场景。",
]:
    story.append(Paragraph("• " + text, bullet))

story.append(Paragraph("参与角色", h2))
story.append(p("服务围绕雇主、参与人、导师、NAV 指导员和决定人组织权限与业务操作。内部归档调用方和管理员入口承担归档关联、数据修复和消息重放等支持职责。"))
story.append(Paragraph("主要外部关系", h2))
integration_rows = [
    ["身份和授权", "Altinn、Axsys、ABAC、Poao", "建立角色范围并校验协议访问权限"],
    ["人员和组织资料", "PDL、Ereg、Norg2、Veilarb Arena", "补齐人员、企业、单位和跟进状态"],
    ["文档和通知", "Dokgen、通知服务、短信、账户登记", "生成 PDF、发送业务提醒并查询雇主账户"],
    ["事件和数据共享", "Kafka、DVH", "发布协议、补贴期和数据仓库消息"],
]
story.append(make_table(["关系类型", "系统", "用途"], integration_rows, [34 * mm, 61 * mm, 68 * mm], 8.3))

story.append(Paragraph("二 组装范围", h1))
coverage_rows = [
    ["Endpoint 总数", metrics.get("total_endpoints") or 83, "事实卡已全部处置"],
    ["纳入 Behavior 的 Endpoint 记录", metrics.get("included_records") or 71, "兼容路由可形成多个 Operation"],
    ["HTTP Operation", metrics.get("operation_count") or 72, "每个 Operation 绑定一个 Endpoint"],
    ["Supporting Read", metrics.get("supporting_read") or 3, "为其他行为提供查询或判断"],
    ["Not Assembled", metrics.get("not_assembled") or 9, "技术、健康检查、代码表或开发辅助接口"],
]
story.append(make_table(["项目", "数量", "说明"], coverage_rows, [61 * mm, 18 * mm, 84 * mm], 8.3, center_cols=(1,)))

story.append(Paragraph("Scenario 结果分布", h2))
outcome_labels = {
    "SUCCESS": "完成预期业务目标",
    "BUSINESS_FAILURE": "业务条件或权限不满足",
    "PARTIAL_FAILURE": "本地和外部效果只完成一部分",
    "NO_CHANGE": "预览、无匹配对象或无需修改",
    "TECHNICAL_FAILURE": "依赖调用或技术处理失败",
}
outcome_order = ["SUCCESS", "BUSINESS_FAILURE", "PARTIAL_FAILURE", "NO_CHANGE", "TECHNICAL_FAILURE"]
outcome_rows = [[key, scenario_outcomes[key], behavior_outcomes[key], outcome_labels[key]] for key in outcome_order]
story.append(make_table(["Outcome", "Scenario", "涉及 Behavior", "含义"], outcome_rows, [42 * mm, 25 * mm, 29 * mm, 67 * mm], 8.1, center_cols=(1, 2)))

story.append(Paragraph("三 Behavior 分类", h1))
category_rows = []
for name, ids, description in categories:
    selected = [item for item in items if item["no"] in ids]
    category_rows.append([name, len(selected), sum(item["operations"] for item in selected), description])
story.append(make_table(["分类", "Behavior", "Operation", "说明"], category_rows, [43 * mm, 23 * mm, 25 * mm, 72 * mm], 8.1, center_cols=(1, 2)))

story.append(PageBreak())
story.append(Paragraph("四 Behavior 完整清单", h1))
story.append(p("下表按业务能力分组列出全部 34 个 Behavior。入口数量指 Behavior 中独立 Operation 的数量，场景数量指这些 Operation 下声明的 Scenario 总数。"))
for category_name, ids, description in categories:
    selected = [item for item in items if item["no"] in ids]
    rows = [[item["no"], item["name"], item["goal"], f'{item["operations"]} / {item["scenarios"]}'] for item in selected]
    block = [
        Paragraph(category_name, h2),
        p(description, note),
        make_table(["序号", "Behavior", "目标", "入口 / 场景"], rows, [13 * mm, 46 * mm, 82 * mm, 22 * mm], 7.8, center_cols=(0, 3)),
        Spacer(1, 2 * mm),
    ]
    story.extend(block)

story.append(Paragraph("五 模型阅读说明", h1))
story.append(Paragraph("入口关系", h2))
for text in [
    "A -> B 表示事实卡支持该调用顺序。",
    "A | B 表示替代入口，不表示 A 必须先于 B。",
    "问号表示可选步骤，星号表示该操作可以重复发生。",
    "INDEPENDENT 表示多个入口服务于同一业务能力，但没有固定顺序。",
]:
    story.append(Paragraph("• " + text, bullet))

story.append(Paragraph("步骤和效果", h2))
story.append(p(
    "每个 Operation 只绑定一个 Endpoint。Scenario 记录该入口的条件和结果，Flow Step 按执行顺序描述动作。"
    "状态变化、同步外部调用、异步后续和失败结果均放在触发它们的步骤中，因此可以直接判断哪个入口和哪个步骤产生了具体效果。"
))
story.append(Paragraph("当前边界", h2))
story.append(p(
    "当前版本是基于 Endpoint 事实卡形成的组装结果。31 个 Behavior 仍受到 NEEDS_REVIEW 项影响，主要涉及缓存和 fallback、"
    "运行时 Feature 配置、事务边界、未等待的异步任务、消息最终送达、幂等和补偿。这些不确定项不会改变已经确认的入口和本地业务步骤，"
    "但会影响失败传播、最终一致性和部分成功的判定。"
))
story.append(Paragraph("未独立组装的 Endpoint", h2))
story.append(p(
    "3 个 Supporting Read Endpoint 只为其他业务流程提供导航或校验信息。9 个 Not Assembled Endpoint 属于 Feature Toggle 查询、健康检查、"
    "内部开发辅助接口或静态代码表查询，因此没有形成独立 Business Behavior。"
))

story.append(Paragraph("六 数据来源", h1))
for source in [
    "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml",
    "ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md",
    "ground-truth/projects/tiltaksgjennomforing/endpoint-facts/index.yaml",
    "src/main/resources/config/application.yaml",
]:
    story.append(p(source, note))

doc.build(story)
print(OUTPUT)
