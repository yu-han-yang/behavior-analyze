import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const SKILL_DIR = "/Users/yangyuhan/.codex/plugins/cache/openai-primary-runtime/presentations/26.923.10815/skills/presentations";
const WORKSPACE = "/Users/yangyuhan/behavior-analyze/familie-ba-sak";
const STAGING = path.join(WORKSPACE, ".codex-finalizer/endpoint-behavior-v1");
const FINAL = path.join(WORKSPACE, "reports/endpoint-behavior-manual-assembly-group-meeting.pptx");
const RUNTIME_PYTHON = "/Users/yangyuhan/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3";

const { finalizePresentation } = await import(pathToFileURL(
  path.join(SKILL_DIR, "container_tools/artifact_tool_utils.mjs"),
).href);

const W = 1280;
const H = 720;
const FONT = "PingFang SC";
const COLORS = {
  navy: "#0E2038",
  ink: "#15263A",
  blue: "#2F6BFF",
  cyan: "#18A6A6",
  green: "#178A62",
  orange: "#E78135",
  red: "#C94B49",
  paper: "#F6F7F4",
  white: "#FFFFFF",
  paleBlue: "#EAF0FF",
  paleCyan: "#E5F5F3",
  paleOrange: "#FFF0E3",
  line: "#CED6DF",
  muted: "#5D6977",
  code: "#172536",
};

const presentation = Presentation.create({ slideSize: { width: W, height: H } });

function addShape(slide, geometry, x, y, w, h, fill, lineFill = "none", radius = 0) {
  const config = {
    geometry,
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: lineFill === "none" ? { fill: "none", width: 0 } : { fill: lineFill, width: 1 },
  };
  if (radius && ["rect", "textbox", "roundRect"].includes(geometry)) config.borderRadius = radius;
  return slide.shapes.add(config);
}

function addText(slide, text, x, y, w, h, opts = {}) {
  const box = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: opts.fill ?? "none",
    line: opts.line ? { fill: opts.line, width: opts.lineWidth ?? 1 } : { fill: "none", width: 0 },
    borderRadius: opts.radius ?? 0,
  });
  box.text = text;
  box.text.style = {
    typeface: opts.font ?? FONT,
    fontSize: opts.size ?? 20,
    bold: opts.bold ?? false,
    color: opts.color ?? COLORS.ink,
    alignment: opts.align ?? "left",
    verticalAlignment: opts.valign ?? "top",
    autoFit: opts.autoFit ?? "shrinkText",
    wrap: "square",
    lineSpacing: opts.lineSpacing ?? 1.15,
    insets: opts.insets ?? { top: 6, right: 8, bottom: 6, left: 8 },
  };
  return box;
}

function addTitle(slide, title, index) {
  addText(slide, title, 58, 32, 1110, 54, { size: 34, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addShape(slide, "rect", 58, 90, 70, 5, COLORS.blue);
  addText(slide, String(index).padStart(2, "0"), 1185, 38, 45, 30, { size: 15, color: COLORS.muted, align: "right", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
}

function addFooter(slide, text = "Endpoint 事实卡与 Business Behavior 人工组装") {
  addShape(slide, "line", 58, 684, 1164, 1, "none", COLORS.line);
  addText(slide, text, 58, 690, 700, 20, { size: 11, color: COLORS.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
}

function note(slide, text) {
  slide.speakerNotes.textFrame.setText(text);
}

// Slide 1: cover
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.navy;
  addShape(slide, "rect", 0, 0, 18, H, COLORS.blue);
  addShape(slide, "rect", 885, 0, 395, H, "#132A49");
  addShape(slide, "ellipse", 958, 95, 210, 210, "#1B3B64");
  addShape(slide, "ellipse", 1038, 175, 210, 210, "#2F6BFF");
  addShape(slide, "ellipse", 918, 305, 210, 210, "#18A6A6");
  addText(slide, "基于 Endpoint 事实卡的\nBusiness Behavior 人工构造", 82, 120, 760, 170, {
    size: 46, bold: true, color: COLORS.white, lineSpacing: 1.08,
    insets: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  addText(slide, "从源码追踪、Endpoint 描述到可读的行为组装", 84, 318, 700, 46, {
    size: 23, color: "#CAD8EA", insets: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  addText(slide, "组会汇报  ·  2026.09", 84, 600, 450, 32, {
    size: 18, color: "#AFC3DA", insets: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  addText(slide, "83", 930, 530, 110, 58, { size: 44, bold: true, color: COLORS.white, align: "center", valign: "middle" });
  addText(slide, "Endpoint", 922, 590, 126, 28, { size: 16, color: "#C7D5E8", align: "center" });
  addText(slide, "34", 1080, 530, 110, 58, { size: 44, bold: true, color: COLORS.white, align: "center", valign: "middle" });
  addText(slide, "Behavior", 1072, 590, 126, 28, { size: 16, color: "#C7D5E8", align: "center" });
  note(slide, "数据来源：tiltaksgjennomforing Endpoint 事实卡索引与 assembled-behaviors 汇总。内容采用人工源码追踪和人工组装口径。\n来源文件：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/endpoint-facts/index.yaml；/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md");
}

// Slide 2: workflow and counts
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.paper;
  addTitle(slide, "人工构造流程：先固定 Endpoint 事实，再组装业务行为", 2);

  const steps = [
    { n: "01", t: "建立入口清单", d: "枚举 Controller、HTTP 方法和路由", c: COLORS.paleBlue, a: COLORS.blue },
    { n: "02", t: "逐入口追踪", d: "沿调用链核对分支、读写和外部调用", c: COLORS.paleCyan, a: COLORS.cyan },
    { n: "03", t: "形成事实卡", d: "记录作用、前置条件、流程与不确定项", c: "#ECF3F8", a: "#397A9B" },
    { n: "04", t: "人工组装 Behavior", d: "按业务目标聚合，并保留入口到效果的对应关系", c: COLORS.paleOrange, a: COLORS.orange },
  ];
  steps.forEach((s, i) => {
    const x = 62 + i * 300;
    addText(slide, s.n, x, 142, 52, 32, { size: 16, bold: true, color: s.a, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addShape(slide, "rect", x, 181, 246, 125, s.c, "none", 14);
    addText(slide, s.t, x + 16, 194, 214, 34, { size: 22, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, s.d, x + 16, 236, 214, 55, { size: 17, color: COLORS.muted, lineSpacing: 1.2, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (i < steps.length - 1) addShape(slide, "chevron", x + 257, 224, 28, 32, s.a);
  });

  addText(slide, "当前结果", 62, 370, 160, 34, { size: 22, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const metrics = [
    ["83", "Endpoint 已逐项处置"],
    ["71", "纳入 Behavior 的 Endpoint 记录"],
    ["72", "对应 HTTP operation"],
    ["34", "人工组装的 Behavior"],
  ];
  metrics.forEach((m, i) => {
    const x = 62 + i * 290;
    addText(slide, m[0], x, 426, 105, 64, { size: 43, bold: true, color: i === 3 ? COLORS.orange : COLORS.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, m[1], x + 112, 435, 150, 48, { size: 17, color: COLORS.ink, valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  addShape(slide, "rect", 62, 535, 1158, 86, COLORS.white, COLORS.line, 10);
  addText(slide, "原则", 80, 553, 70, 30, { size: 18, bold: true, color: COLORS.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "事实卡描述单个入口；Behavior 描述围绕同一业务目标的一个或多个操作。顺序只在源码与业务事实明确支持时声明。", 154, 548, 1020, 46, { size: 19, color: COLORS.ink, valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addFooter(slide);
  note(slide, "汇总数据来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md。83 个 Endpoint 已全部处置，其中 71 个 INCLUDED 记录对应 72 个路由 operation，组装为 34 个 Behavior。");
}

// Slide 3: endpoint fact card structure
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.paper;
  addTitle(slide, "Endpoint 描述的核心：回答“它在什么条件下做了什么”", 3);
  addText(slide, "单个 Endpoint 先独立分析，避免在组装 Behavior 时反推或补写源码事实。", 60, 108, 1120, 38, { size: 19, color: COLORS.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  const rows = [
    ["① 基本信息", "路由、Handler、类型、分析状态"],
    ["② 实际作用", "从业务角度说明该入口完成的工作"],
    ["③ 输入与前置检查", "身份、权限、参数、对象状态与 guard"],
    ["④ 公共执行链", "从 Controller 到持久化或外部调用的主路径"],
    ["⑤ 分支与流程", "逐分支列出 when、step、效果与 outcome"],
    ["⑥ 影响与边界", "状态、跨服务、异步、失败及待人工判断项"],
  ];
  rows.forEach((r, i) => {
    const y = 169 + i * 72;
    addText(slide, r[0], 66, y, 225, 49, { size: 19, bold: true, color: i < 4 ? COLORS.blue : COLORS.orange, valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addShape(slide, "rect", 300, y - 2, 2, 52, i < 4 ? COLORS.blue : COLORS.orange);
    addText(slide, r[1], 324, y, 470, 49, { size: 18, color: COLORS.ink, valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });

  addShape(slide, "rect", 840, 164, 360, 418, COLORS.navy, "none", 18);
  addText(slide, "人工核对重点", 872, 193, 290, 38, { size: 24, bold: true, color: COLORS.white, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const checks = [
    "每个分支是否有真实 guard",
    "每次状态变化是否绑定到具体步骤",
    "远端调用与本地写入是否区分",
    "异步效果是否被误写成同步完成",
    "无法静态确认的内容是否显式保留",
  ];
  checks.forEach((t, i) => {
    addShape(slide, "ellipse", 872, 258 + i * 57, 24, 24, i === 4 ? COLORS.orange : COLORS.cyan);
    addText(slide, "✓", 873, 256 + i * 57, 22, 27, { size: 15, bold: true, color: COLORS.white, align: "center", valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, t, 910, 252 + i * 57, 250, 38, { size: 17, color: "#E4ECF5", valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  addFooter(slide);
  note(slide, "结构来源：Endpoint Source Fact Card 固定 1—10 章节。为汇报清晰度，本页把十个章节归纳为六类核心信息。实际卡片保留证据范围与人工决定事项。示例文件：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/endpoint-facts/controllers/AvtaleController.md");
}

// Slide 4: endpoint excerpt
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.paper;
  addTitle(slide, "Endpoint 描述截取：POST /avtaler/{avtaleId}/forkort", 4);
  addText(slide, "实际作用：提前结束已批准协议，创建新内容版本，并同步调整受影响的补贴期。", 60, 106, 1160, 40, { size: 19, color: COLORS.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  addShape(slide, "rect", 60, 158, 760, 472, COLORS.code, "none", 14);
  addText(slide, "branch: 缩短并调整补贴期", 83, 179, 700, 29, { size: 19, bold: true, color: "#8FC5FF", insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  const excerpt = [
    ["STEP 1", "校验访问、协议状态、新结束日期、付款边界和原因", ""],
    ["STEP 2", "创建缩短后的新内容版本", "AvtaleInnhold：旧版本 → FORKORTE 新版本\nsluttDato：旧日期 → 请求日期"],
    ["STEP 3", "调整未处理、已拒绝和已批准补贴期", "AVSLÅTT.active：true → false\n替代期：不存在 → UBEHANDLET\nGODKJENT.status：GODKJENT → ANNULLERT（适用时）"],
    ["STEP 4", "保存协议、提醒和审计记录", "提交后异步发送协议、DVH 和补贴期消息"],
  ];
  let yy = 221;
  excerpt.forEach((e, i) => {
    const h = i === 2 ? 126 : (i === 1 ? 100 : 75);
    addText(slide, e[0], 84, yy, 84, 28, { size: 15, bold: true, color: i === 0 ? "#8FD9CB" : "#F7B978", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, e[1], 171, yy - 3, 600, 33, { size: 17, bold: true, color: COLORS.white, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (e[2]) addText(slide, e[2], 171, yy + 30, 602, h - 33, { size: 15.5, color: "#C7D5E8", lineSpacing: 1.12, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (i < excerpt.length - 1) addShape(slide, "line", 98, yy + h - 2, 675, 1, "none", "#34506E");
    yy += h;
  });
  addText(slide, "outcome: SUCCESS", 84, 590, 300, 28, { size: 16, bold: true, color: "#8FD9CB", insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  addText(slide, "从截取中可以直接读出", 865, 175, 330, 34, { size: 23, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const insights = [
    ["入口边界", "该描述只对应一个 HTTP Endpoint"],
    ["因果关系", "每个 stateChanges 都挂在发生它的 step 下"],
    ["效果类型", "本地状态变化与提交后异步消息分开记录"],
    ["失败边界", "本地事务回滚不等同于远端效果回滚"],
  ];
  insights.forEach((it, i) => {
    const y = 236 + i * 89;
    addText(slide, it[0], 865, y, 105, 30, { size: 17, bold: true, color: i === 1 ? COLORS.orange : COLORS.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, it[1], 865, y + 29, 320, 47, { size: 17, color: COLORS.ink, lineSpacing: 1.15, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  addFooter(slide, "Endpoint 描述截取自 AvtaleController 事实卡");
  note(slide, "Endpoint 描述截取来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/endpoint-facts/controllers/AvtaleController.md，章节 POST /avtaler/{avtaleId}/forkort。为适配汇报版面仅保留主成功分支的关键步骤与效果，原卡片还包含 guard 失败、部分成功与人工复核事项。");
}

// Slide 5: behavior fields
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.paper;
  addTitle(slide, "Behavior 字段只保留“业务目标、入口和可验证效果”", 5);
  addText(slide, "Behavior 不重复源码细节，而是把多个 Endpoint 组织为便于阅读和复核的业务单元。", 60, 107, 1130, 37, { size: 19, color: COLORS.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  const hierarchy = [
    { x: 64, y: 181, w: 238, h: 82, fill: COLORS.navy, title: "Behavior", detail: "name · goal · lifecycle", color: COLORS.white },
    { x: 157, y: 298, w: 238, h: 82, fill: COLORS.paleBlue, title: "Operation", detail: "endpoint · purpose · position", color: COLORS.navy },
    { x: 250, y: 415, w: 238, h: 82, fill: COLORS.paleCyan, title: "Scenario", detail: "when · outcome", color: COLORS.navy },
    { x: 343, y: 532, w: 238, h: 82, fill: COLORS.paleOrange, title: "Flow Step", detail: "action · effects · onFailure", color: COLORS.navy },
  ];
  hierarchy.forEach((b, i) => {
    addShape(slide, "rect", b.x, b.y, b.w, b.h, b.fill, "none", 13);
    addText(slide, b.title, b.x + 16, b.y + 12, b.w - 32, 29, { size: 21, bold: true, color: b.color, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, b.detail, b.x + 16, b.y + 47, b.w - 32, 24, { size: 15.5, color: b.color === COLORS.white ? "#C8D7EA" : COLORS.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (i < hierarchy.length - 1) addShape(slide, "chevron", b.x + b.w - 4, b.y + 72, 42, 30, i < 2 ? COLORS.blue : COLORS.orange);
  });

  const fields = [
    ["name / goal", "行为名称与业务目标"],
    ["lifecycle", "允许的入口关系，如 VALIDATE? → UPDATE"],
    ["operations", "一个 Operation 绑定一个 Endpoint"],
    ["requires / when", "操作前置条件与场景分支"],
    ["flow", "按执行顺序描述步骤"],
    ["stateChanges", "绑定到具体 step 的状态转移"],
    ["external / asyncEffects", "区分同步跨服务与异步后续"],
    ["outcome / onFailure", "成功、无变化、失败或部分失败"],
  ];
  addText(slide, "关键字段", 660, 171, 220, 36, { size: 23, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  fields.forEach((f, i) => {
    const y = 222 + i * 51;
    addText(slide, f[0], 660, y, 232, 31, { size: 17, bold: true, color: i >= 5 ? COLORS.orange : COLORS.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, f[1], 900, y, 315, 31, { size: 17, color: COLORS.ink, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addShape(slide, "line", 660, y + 37, 555, 1, "none", COLORS.line);
  });
  addShape(slide, "rect", 660, 630, 555, 36, COLORS.paleOrange, "none", 8);
  addText(slide, "核心约束：效果必须位于触发它的 flow step 内。", 676, 635, 520, 25, { size: 17, bold: true, color: COLORS.orange, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addFooter(slide);
  note(slide, "Behavior 字段来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml。汇报中省略证据引用、置信度等实现性字段，保留人工阅读和复核需要的核心字段。");
}

// Slide 6: multi-endpoint mapping
{
  const slide = presentation.slides.add();
  slide.background.fill = COLORS.paper;
  addTitle(slide, "多入口 Behavior：先说明关系，再逐入口绑定步骤与效果", 6);

  addText(slide, "示例：缩短协议", 62, 111, 250, 38, { size: 25, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "lifecycle  VALIDATE?  →  UPDATE", 815, 111, 395, 38, { size: 20, bold: true, color: COLORS.blue, align: "right", insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  // left operation
  addShape(slide, "rect", 64, 176, 445, 380, COLORS.white, COLORS.line, 14);
  addText(slide, "可选预览入口", 88, 196, 180, 31, { size: 19, bold: true, color: COLORS.cyan, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "POST …/forkort-dry-run", 88, 236, 360, 32, { size: 18, bold: true, color: COLORS.navy, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "purpose", 88, 285, 80, 25, { size: 15, bold: true, color: COLORS.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "预览缩短结果，不持久化", 175, 282, 285, 30, { size: 17, color: COLORS.ink, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "STEP 1", 88, 340, 78, 27, { size: 15, bold: true, color: COLORS.cyan, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "校验并计算模拟结果", 175, 337, 270, 31, { size: 17, color: COLORS.ink, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "STEP 2", 88, 395, 78, 27, { size: 15, bold: true, color: COLORS.cyan, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "返回模拟对象", 175, 392, 270, 31, { size: 17, color: COLORS.ink, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "outcome  NO_CHANGE", 88, 485, 290, 30, { size: 17, bold: true, color: COLORS.cyan, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  addShape(slide, "chevron", 530, 325, 60, 60, COLORS.blue);
  addText(slide, "可省略", 523, 392, 75, 24, { size: 14, color: COLORS.muted, align: "center", insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  // right operation
  addShape(slide, "rect", 612, 176, 604, 380, COLORS.navy, "none", 14);
  addText(slide, "实际更新入口", 638, 196, 190, 31, { size: 19, bold: true, color: "#8FC5FF", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "POST …/forkort", 638, 236, 430, 32, { size: 18, bold: true, color: COLORS.white, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const opRows = [
    ["STEP 1", "校验访问、日期、付款边界和原因", ""],
    ["STEP 2", "创建新内容版本", "AvtaleInnhold：旧版本 → FORKORTE 新版本"],
    ["STEP 3", "调整补贴期", "AVSLÅTT → 非活动；替代期 → UBEHANDLET；适用时 GODKJENT → ANNULLERT"],
    ["STEP 4", "保存并提交异步消息", "本地记录持久化；提交后消息独立完成"],
  ];
  opRows.forEach((r, i) => {
    const y = 287 + i * 58;
    addText(slide, r[0], 638, y, 75, 25, { size: 14.5, bold: true, color: i < 2 ? "#8FC5FF" : "#F7B978", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    addText(slide, r[1], 717, y - 2, 450, 27, { size: 16.5, bold: true, color: COLORS.white, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (r[2]) addText(slide, r[2], 717, y + 23, 460, 30, { size: 13.8, color: "#C8D7EA", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  addText(slide, "outcome  SUCCESS / PARTIAL_FAILURE", 638, 513, 475, 27, { size: 16, bold: true, color: "#8FD9CB", insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  addShape(slide, "rect", 64, 590, 1152, 64, COLORS.paleBlue, "none", 10);
  addText(slide, "检查标准", 84, 609, 108, 27, { size: 17, bold: true, color: COLORS.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addText(slide, "每个 Endpoint 单独拥有 operation 和 scenario；每个步骤直接携带其状态变化、外部效果和失败结果。", 196, 604, 975, 35, { size: 18, color: COLORS.ink, valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  addFooter(slide, "汇报结论：可读性来自入口、步骤与效果的一一对应");
  note(slide, "示例来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml 中“缩短协议” Behavior。dry-run 为可选预览，不是实际更新的必选前置；实际更新入口可直接调用。");
}

await fs.mkdir(STAGING, { recursive: true });
await fs.mkdir(path.dirname(FINAL), { recursive: true });
const candidatePath = path.join(STAGING, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const requirements = {
  explicitTotalSlideCount: 6,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
};
const fontPolicy = {
  basis: "design",
  families: [FONT],
};

await finalizePresentation({
  ...requirements,
  workspaceDir: WORKSPACE,
  candidatePath,
  finalPath: FINAL,
  pythonExecutable: RUNTIME_PYTHON,
  integrityValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(SKILL_DIR, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: [
    "--expected-slide-size-emu", "12192000,6858000",
    "--validate-bullet-geometry",
    "--validate-heading-fit",
  ],
  requiredNativeTableOwnerSlides: [],
  fontPolicy,
  verifyArtifactToolImport: true,
  receiptPath: path.join(STAGING, "endpoint-behavior-manual-assembly-group-meeting.pptx.validation.json"),
});

console.log(FINAL);
