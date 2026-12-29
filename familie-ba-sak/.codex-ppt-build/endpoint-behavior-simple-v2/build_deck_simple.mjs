import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const SKILL_DIR = "/Users/yangyuhan/.codex/plugins/cache/openai-primary-runtime/presentations/26.923.10815/skills/presentations";
const WORKSPACE = "/Users/yangyuhan/behavior-analyze/familie-ba-sak";
const STAGING = path.join(WORKSPACE, ".codex-finalizer/endpoint-behavior-simple-v2");
const FINAL = path.join(WORKSPACE, "reports/endpoint-behavior-manual-assembly-group-meeting-simple.pptx");
const RUNTIME_PYTHON = "/Users/yangyuhan/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3";
const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL_DIR, "container_tools/artifact_tool_utils.mjs")).href);

const W = 1280;
const H = 720;
const FONT = "PingFang SC";
const C = {
  text: "#222222",
  muted: "#666666",
  blue: "#2E5AAC",
  blueLight: "#EDF2FA",
  line: "#D8DDE5",
  gray: "#F4F5F7",
  white: "#FFFFFF",
  orange: "#B96328",
};

const presentation = Presentation.create({ slideSize: { width: W, height: H } });

function shape(slide, geometry, x, y, w, h, fill = "none", line = "none") {
  return slide.shapes.add({
    geometry,
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: line === "none" ? { fill: "none", width: 0 } : { fill: line, width: 1 },
  });
}

function text(slide, value, x, y, w, h, opts = {}) {
  const box = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: opts.fill ?? "none",
    line: opts.line ? { fill: opts.line, width: 1 } : { fill: "none", width: 0 },
  });
  box.text = value;
  box.text.style = {
    typeface: FONT,
    fontSize: opts.size ?? 19,
    bold: opts.bold ?? false,
    color: opts.color ?? C.text,
    alignment: opts.align ?? "left",
    verticalAlignment: opts.valign ?? "top",
    autoFit: "shrinkText",
    wrap: "square",
    lineSpacing: opts.lineSpacing ?? 1.15,
    insets: opts.insets ?? { top: 4, right: 6, bottom: 4, left: 6 },
  };
  return box;
}

function title(slide, value, page) {
  text(slide, value, 68, 36, 1080, 52, { size: 32, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  shape(slide, "line", 68, 99, 1144, 1, "none", C.line);
  text(slide, String(page).padStart(2, "0"), 1168, 42, 42, 25, { size: 14, color: C.muted, align: "right", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
}

function footer(slide, value = "Endpoint 事实卡与 Business Behavior 人工组装") {
  shape(slide, "line", 68, 678, 1144, 1, "none", C.line);
  text(slide, value, 68, 686, 700, 18, { size: 10.5, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
}

function notes(slide, value) {
  slide.speakerNotes.textFrame.setText(value);
}

// 1. Cover
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  shape(slide, "rect", 76, 118, 8, 210, C.blue);
  text(slide, "基于 Endpoint 事实卡的\nBusiness Behavior 人工构造", 112, 116, 950, 145, {
    size: 45, bold: true, lineSpacing: 1.08, insets: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  text(slide, "源码追踪、Endpoint 描述与 Behavior 组装", 114, 292, 770, 40, {
    size: 22, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 },
  });
  shape(slide, "line", 114, 386, 950, 1, "none", C.line);
  text(slide, "83 个 Endpoint", 114, 422, 220, 34, { size: 21, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "34 个 Behavior", 355, 422, 220, 34, { size: 21, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "组会汇报  2026.09", 114, 610, 350, 28, { size: 17, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  notes(slide, "数据来源：tiltaksgjennomforing Endpoint 事实卡索引与 assembled-behaviors 汇总。内容采用人工源码追踪和人工组装口径。\n来源文件：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/endpoint-facts/index.yaml；/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md");
}

// 2. Workflow
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  title(slide, "人工构造流程", 2);
  text(slide, "先完成单个 Endpoint 的事实描述，再按业务目标组装 Behavior。", 68, 119, 980, 34, { size: 19, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  const items = [
    ["01", "建立入口清单", "枚举 Controller、HTTP 方法和路由"],
    ["02", "逐入口追踪", "核对分支、读写和外部调用"],
    ["03", "形成事实卡", "记录作用、前置条件和流程"],
    ["04", "组装 Behavior", "按业务目标聚合相关操作"],
  ];
  items.forEach((it, i) => {
    const x = 68 + i * 290;
    text(slide, it[0], x, 188, 55, 30, { size: 18, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, it[1], x, 232, 240, 34, { size: 22, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, it[2], x, 276, 240, 58, { size: 17, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (i < items.length - 1) shape(slide, "line", x + 248, 211, 34, 1, "none", C.line);
  });

  shape(slide, "line", 68, 372, 1144, 1, "none", C.line);
  text(slide, "当前结果", 68, 401, 170, 34, { size: 22, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const stats = [["83", "Endpoint 已处置"], ["71", "纳入 Behavior 的记录"], ["72", "HTTP operation"], ["34", "Behavior"]];
  stats.forEach((s, i) => {
    const x = 68 + i * 287;
    text(slide, s[0], x, 462, 80, 52, { size: 38, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, s[1], x + 90, 470, 170, 36, { size: 17, color: C.text, valign: "middle", insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  text(slide, "事实卡描述单个入口。Behavior 描述围绕同一业务目标的一个或多个操作。只有源码和业务事实明确支持时，才声明操作顺序。", 68, 568, 1110, 62, { size: 18, color: C.text, fill: C.gray, insets: { top: 13, right: 14, bottom: 10, left: 14 } });
  footer(slide);
  notes(slide, "汇总数据来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/assembly-summary.md。83 个 Endpoint 已全部处置，其中 71 个 INCLUDED 记录对应 72 个路由 operation，组装为 34 个 Behavior。");
}

// 3. Endpoint structure
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  title(slide, "Endpoint 描述结构", 3);
  text(slide, "每个 Endpoint 独立分析，避免在组装 Behavior 时补写源码事实。", 68, 119, 1080, 34, { size: 19, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  const rows = [
    ["基本信息", "路由、Handler、类型和分析状态"],
    ["实际作用", "从业务角度说明入口完成的工作"],
    ["输入与前置检查", "身份、权限、参数、对象状态和 guard"],
    ["公共执行链", "从 Controller 到持久化或外部调用的主路径"],
    ["分支与流程", "逐分支记录 when、step、效果和 outcome"],
    ["影响与边界", "状态、跨服务、异步、失败和待确认事项"],
  ];
  rows.forEach((r, i) => {
    const y = 183 + i * 66;
    text(slide, String(i + 1).padStart(2, "0"), 70, y, 42, 28, { size: 16, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, r[0], 126, y - 2, 210, 32, { size: 19, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, r[1], 355, y - 2, 540, 32, { size: 18, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    shape(slide, "line", 70, y + 40, 825, 1, "none", C.line);
  });

  text(slide, "人工核对重点", 946, 183, 230, 34, { size: 21, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const checks = [
    "分支是否有真实 guard",
    "状态变化是否绑定到具体步骤",
    "远端调用与本地写入是否区分",
    "异步效果是否被写成同步完成",
    "不确定内容是否明确保留",
  ];
  checks.forEach((c, i) => text(slide, `•  ${c}`, 946, 235 + i * 56, 280, 38, { size: 17, color: C.text, insets: { top: 0, right: 0, bottom: 0, left: 0 } }));
  footer(slide);
  notes(slide, "结构来源：Endpoint Source Fact Card 固定 1—10 章节。为汇报清晰度，本页把十个章节归纳为六类核心信息。示例文件：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/endpoint-facts/controllers/AvtaleController.md");
}

// 4. Endpoint excerpt
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  title(slide, "Endpoint 描述截取", 4);
  text(slide, "POST /avtaler/{avtaleId}/forkort", 68, 118, 620, 36, { size: 22, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "作用：提前结束已批准协议，创建新内容版本，并调整受影响的补贴期。", 68, 157, 1030, 32, { size: 18, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  shape(slide, "rect", 68, 208, 770, 416, C.gray, C.line);
  text(slide, "branch  缩短并调整补贴期", 90, 227, 640, 30, { size: 18, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const flow = [
    ["STEP 1", "校验访问、协议状态、新结束日期、付款边界和原因", ""],
    ["STEP 2", "创建缩短后的新内容版本", "AvtaleInnhold：旧版本 → FORKORTE 新版本\nsluttDato：旧日期 → 请求日期"],
    ["STEP 3", "调整未处理、已拒绝和已批准补贴期", "AVSLÅTT.active：true → false\n替代期：不存在 → UBEHANDLET\n适用时 GODKJENT → ANNULLERT"],
    ["STEP 4", "保存协议、提醒和审计记录", "提交后异步发送协议、DVH 和补贴期消息"],
  ];
  let y = 278;
  flow.forEach((r, i) => {
    const h = i === 2 ? 112 : (i === 1 ? 92 : 68);
    text(slide, r[0], 90, y, 78, 25, { size: 14.5, bold: true, color: i === 0 ? C.blue : C.orange, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, r[1], 178, y - 2, 615, 28, { size: 17, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (r[2]) text(slide, r[2], 178, y + 27, 615, h - 29, { size: 15.5, color: C.muted, lineSpacing: 1.1, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (i < flow.length - 1) shape(slide, "line", 90, y + h - 4, 703, 1, "none", C.line);
    y += h;
  });
  text(slide, "outcome  SUCCESS", 90, 593, 250, 24, { size: 15.5, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  text(slide, "阅读要点", 894, 214, 250, 32, { size: 21, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const points = [
    ["入口", "只对应一个 HTTP Endpoint"],
    ["步骤", "按真实执行顺序排列"],
    ["状态", "挂在发生变化的步骤下"],
    ["异步", "与本地状态写入分开记录"],
    ["失败", "本地回滚不代表远端回滚"],
  ];
  points.forEach((p, i) => {
    const yy = 270 + i * 64;
    text(slide, p[0], 894, yy, 55, 26, { size: 16, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, p[1], 958, yy - 2, 255, 31, { size: 17, color: C.text, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  footer(slide, "Endpoint 描述截取自 AvtaleController 事实卡");
  notes(slide, "Endpoint 描述截取来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/endpoint-facts/controllers/AvtaleController.md，章节 POST /avtaler/{avtaleId}/forkort。为适配汇报版面仅保留主成功分支的关键步骤与效果。");
}

// 5. Behavior fields
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  title(slide, "Behavior 关键字段", 5);
  text(slide, "Behavior 按业务目标组织 Endpoint，只保留阅读和复核需要的信息。", 68, 119, 1000, 34, { size: 19, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  const structure = [
    ["Behavior", "name、goal、lifecycle"],
    ["Operation", "endpoint、purpose、position、requires"],
    ["Scenario", "when、flow、outcome"],
    ["Flow Step", "action、stateChanges、effects、onFailure"],
  ];
  structure.forEach((r, i) => {
    const y = 188 + i * 94;
    text(slide, r[0], 72 + i * 36, y, 190, 32, { size: 20, bold: true, color: i === 0 ? C.blue : C.text, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, r[1], 72 + i * 36, y + 38, 420, 32, { size: 16.5, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (i < structure.length - 1) shape(slide, "line", 72 + i * 36, y + 76, 418, 1, "none", C.line);
  });

  shape(slide, "line", 600, 178, 1, 410, "none", C.line);
  const fields = [
    ["name / goal", "行为名称和业务目标"],
    ["lifecycle", "入口之间允许的关系"],
    ["operations", "一个 Operation 绑定一个 Endpoint"],
    ["requires / when", "操作前置条件和场景分支"],
    ["flow", "按执行顺序描述步骤"],
    ["stateChanges", "绑定到具体 step 的状态转移"],
    ["external / asyncEffects", "同步跨服务调用和异步后续"],
    ["outcome / onFailure", "成功、无变化、失败或部分失败"],
  ];
  fields.forEach((f, i) => {
    const y = 182 + i * 52;
    text(slide, f[0], 638, y, 235, 29, { size: 16.5, bold: true, color: i >= 5 ? C.orange : C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, f[1], 885, y, 315, 29, { size: 16.5, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    shape(slide, "line", 638, y + 37, 562, 1, "none", C.line);
  });
  text(slide, "约束：状态变化、外部调用和失败结果都放在触发它们的 flow step 中。", 638, 620, 562, 38, { size: 17, bold: true, color: C.orange, fill: "#FAF2EC", insets: { top: 8, right: 10, bottom: 7, left: 10 } });
  footer(slide);
  notes(slide, "Behavior 字段来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml。汇报中省略证据引用、置信度等实现性字段，保留人工阅读和复核需要的核心字段。");
}

// 6. Multi-endpoint mapping
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  title(slide, "多入口 Behavior 的表达", 6);
  text(slide, "示例：缩短协议", 68, 120, 300, 34, { size: 22, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "lifecycle：VALIDATE? → UPDATE", 842, 120, 370, 34, { size: 19, bold: true, color: C.blue, align: "right", insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  text(slide, "可选预览入口", 72, 188, 250, 30, { size: 20, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "POST …/forkort-dry-run", 72, 228, 430, 31, { size: 18, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "purpose", 72, 285, 80, 26, { size: 15, bold: true, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "预览缩短结果，不持久化", 162, 282, 340, 30, { size: 17, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "STEP 1", 72, 348, 78, 26, { size: 15, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "校验并计算模拟结果", 162, 345, 310, 30, { size: 17, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "STEP 2", 72, 402, 78, 26, { size: 15, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "返回模拟对象", 162, 399, 310, 30, { size: 17, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "outcome：NO_CHANGE", 72, 488, 300, 28, { size: 17, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  shape(slide, "line", 559, 178, 1, 378, "none", C.line);

  text(slide, "实际更新入口", 620, 188, 250, 30, { size: 20, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  text(slide, "POST …/forkort", 620, 228, 430, 31, { size: 18, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  const actual = [
    ["STEP 1", "校验访问、日期、付款边界和原因", ""],
    ["STEP 2", "创建新内容版本", "AvtaleInnhold：旧版本 → FORKORTE 新版本"],
    ["STEP 3", "调整补贴期", "AVSLÅTT → 非活动；替代期 → UBEHANDLET；适用时 GODKJENT → ANNULLERT"],
    ["STEP 4", "保存并提交异步消息", "本地记录持久化；提交后消息独立完成"],
  ];
  actual.forEach((r, i) => {
    const y = 292 + i * 63;
    text(slide, r[0], 620, y, 78, 25, { size: 14.5, bold: true, color: i < 2 ? C.blue : C.orange, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    text(slide, r[1], 708, y - 2, 450, 27, { size: 16.5, bold: true, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
    if (r[2]) text(slide, r[2], 708, y + 24, 470, 30, { size: 14.5, color: C.muted, insets: { top: 0, right: 0, bottom: 0, left: 0 } });
  });
  text(slide, "outcome：SUCCESS / PARTIAL_FAILURE", 620, 546, 460, 28, { size: 16.5, bold: true, color: C.blue, insets: { top: 0, right: 0, bottom: 0, left: 0 } });

  text(slide, "每个 Endpoint 拥有独立的 operation 和 scenario。每个步骤直接记录其状态变化、外部效果和失败结果。", 68, 606, 1144, 48, { size: 18, fill: C.gray, insets: { top: 10, right: 12, bottom: 8, left: 12 } });
  footer(slide, "可读性来自入口、步骤和效果的一一对应");
  notes(slide, "示例来源：/Users/yangyuhan/behavior-analyze/tiltaksgjennomforing/ground-truth/projects/tiltaksgjennomforing/assembled-behaviors/behaviors.yaml 中“缩短协议” Behavior。dry-run 为可选预览，不是实际更新的必选前置；实际更新入口可直接调用。");
}

await fs.mkdir(STAGING, { recursive: true });
await fs.mkdir(path.dirname(FINAL), { recursive: true });
const candidatePath = path.join(STAGING, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

await finalizePresentation({
  explicitTotalSlideCount: 6,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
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
  fontPolicy: { basis: "design", families: [FONT] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(STAGING, "endpoint-behavior-manual-assembly-group-meeting-simple.pptx.validation.json"),
});

console.log(FINAL);
