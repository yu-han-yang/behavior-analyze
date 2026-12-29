import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = process.cwd();
const stage = path.join(root, ".codex-finalizer/midterm-dsl-nov18");
const skill = "/Users/yangyuhan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1112.11217/skills/presentations";
const runtime = "/Users/yangyuhan/.cache/codex-runtimes/codex-primary-runtime/dependencies";
const final = path.join(root, "outputs/中期答辩_研究内容一_Business_Behavior_DSL.pptx");
const font = "PingFang SC";
const mono = "Menlo";
const C = {
  ink: "#172641", body: "#253753", dim: "#50627B", blue: "#1C51A6",
  mid: "#3965A1", line: "#D4DEEC", soft: "#EEF4FD", frost: "#F6F8FC",
  white: "#FFFFFF", teal: "#0E665D", mint: "#EAF6F3", danger: "#963C27",
  peach: "#FDF1EA", trace: "#617899", pale: "#C9D7EE",
};
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const gt = "ground-truth/projects/familie-ba-sak/";
const multi = gt + "assembled-behaviors/multi-call-v1/";

function shape(s, g, x, y, w, h, fill = "none", stroke = "none", sw = 0) {
  return s.shapes.add({
    geometry: g, position: { left: x, top: y, width: w, height: h },
    fill, line: { style: "solid", fill: stroke, width: sw },
  });
}

function txt(s, value, x, y, w, h, opt = {}) {
  const b = shape(s, "textbox", x, y, w, h);
  b.text = value;
  b.text.style = {
    typeface: opt.font ?? font, fontSize: opt.size ?? 23, bold: opt.bold ?? false,
    color: opt.color ?? C.body, alignment: opt.align ?? "left",
    verticalAlignment: opt.valign ?? "middle", insets: 0, wrap: "none", autoFit: "none",
  };
  return b;
}

function rule(s, x, y, w, fill = C.line) {
  shape(s, "rect", x, y, w, 1, fill);
}

function page(title, sub) {
  const s = deck.slides.add();
  s.background.fill = C.white;
  shape(s, "rect", 64, 35, 27, 4, C.blue);
  txt(s, "研究内容一  /  Business Behavior DSL", 64, 45, 700, 26, { size: 16, bold: true, color: C.blue });
  txt(s, title, 64, 78, 1150, 61, { size: 46, bold: true, color: C.ink });
  txt(s, sub, 65, 144, 1150, 37, { size: 24, color: C.dim });
  rule(s, 64, 668, 1152);
  txt(s, String(deck.slides.items.length).padStart(2, "0"), 1150, 675, 66, 22,
    { size: 14, color: C.dim, align: "right" });
  return s;
}

function foot(s, note) {
  txt(s, note, 64, 675, 1065, 23, { size: 14, color: C.dim });
}

function notes(s, body, sources) {
  s.speakerNotes.textFrame.setText(body + "\n\n证据来源\n" + sources.join("\n"));
}

function matrix(s, values, widths, heights, top, opt = {}) {
  const t = s.tables.add({
    rows: values.length, columns: widths.length, left: 64, top,
    width: widths.reduce((a, b) => a + b), height: heights.reduce((a, b) => a + b),
    columnWidths: widths, values,
  });
  t.styleOptions = { headerRow: false, bandedRows: false, firstColumn: false };
  for (let i = 0; i < values.length; i++) {
    t.rows[i].height = heights[i];
    for (let j = 0; j < widths.length; j++) {
      const header = i === 0;
      const emphasis = j === 0 && !header;
      t.cells.block({ row: i, column: j, rowCount: 1, columnCount: 1 }).assign({
        fill: header ? C.ink : i % 2 === 0 ? C.frost : C.white,
        margins: { left: 15, right: 11, top: 4, bottom: 4 }, anchor: "center",
        textStyle: {
          typeface: font, fontSize: header ? 21 : (opt.columnSizes?.[j] ?? opt.size ?? 22),
          bold: header || emphasis, color: header ? C.white : emphasis ? C.blue : C.body,
        },
      });
    }
  }
  t.borders.assign({ style: "solid", fill: C.line, width: 0.75 });
  return t;
}

function node(s, label, x, y, w, h, type = "call") {
  const [fill, stroke, color] = {
    call: [C.soft, C.mid, C.ink], read: [C.mint, C.teal, C.teal],
    action: [C.frost, C.trace, C.ink], stop: [C.peach, C.danger, C.danger],
  }[type];
  const b = shape(s, "roundRect", x, y, w, h, fill, stroke, 1.65);
  b.borderRadius = 10;
  b.text = label;
  b.text.style = {
    typeface: font, fontSize: 19, bold: true, color, alignment: "center",
    verticalAlignment: "middle", insets: 2, wrap: "none", autoFit: "none",
  };
  return b;
}

function decision(s, label, x, y, w, h) {
  const d = shape(s, "diamond", x, y, w, h, C.white, C.mid, 1.8);
  txt(s, label, x + 17, y + 13, w - 34, h - 26,
    { size: 18, bold: true, align: "center", color: C.ink });
  return d;
}

function dot(s, x, y, finalDot = false) {
  if (!finalDot) return shape(s, "ellipse", x - 7, y - 7, 14, 14, C.ink);
  const d = shape(s, "ellipse", x - 10, y - 10, 20, 20, C.white, C.teal, 1.8);
  shape(s, "ellipse", x - 5.2, y - 5.2, 10.4, 10.4, C.teal);
  return d;
}

function wire(s, a, b, from, to, opt = {}) {
  return s.shapes.connect(a, b, {
    kind: "straight", fromSide: from, toSide: to,
    line: { style: "solid", fill: opt.color ?? C.trace, width: 2.05 },
    tail: opt.tip === false ? undefined : { type: "triangle", width: "med", length: "med" },
  });
}

function elbow(s, source, from, points, target, to) {
  let current = source;
  let side = from;
  for (const [x, y, incoming, outgoing] of points) {
    const p = shape(s, "ellipse", x - 0.5, y - 0.5, 1, 1);
    wire(s, current, p, side, incoming, { tip: false });
    current = p;
    side = outgoing;
  }
  wire(s, current, target, side, to);
}

function callout(s, label, copy, x, y, width) {
  rule(s, x, y, width);
  txt(s, label, x, y + 12, width, 28, { size: 19, bold: true, color: C.blue });
  txt(s, copy, x, y + 44, width, 31, { size: 21, color: C.ink });
}

{
  const s = page("面向 API 测试的业务行为 DSL",
    "以业务目标组织用例，把调用顺序、数据关联和状态断言写入同一份模型。");
  const cols = [
    [64, "Endpoint", "单入口语义", "一次请求做了什么？",
      "记录请求与响应、业务分支、失败和副作用。\n例如暂停接口会建立活跃等待记录，\n将处理置为 SATT_PÅ_VENT。",
      "同一接口定义可在多个业务流程中复用。"],
    [662, "Business Behavior", "跨端点编排", "多次请求怎样达成业务目标？",
      "通过 endpointRef 引用端点并绑定参数，\n声明何时继续、要读回什么、何时结束。\n例如暂停后确认等待，再按需调整并恢复。",
      "独立表达跨请求的顺序、状态与数据依赖。"],
  ];
  for (const [x, title, cn, question, text, reason] of cols) {
    rule(s, x, 222, 554, C.mid);
    txt(s, title, x, 240, 550, 53, { size: 43, bold: true, color: C.ink });
    txt(s, cn, x, 298, 540, 31, { size: 22, bold: true, color: C.blue });
    txt(s, question, x, 350, 550, 35, { size: 26, bold: true, color: C.ink });
    txt(s, text, x, 402, 550, 113, { size: 22, valign: "top" });
    txt(s, reason, x, 532, 554, 38, { size: 22, bold: true, color: C.teal });
  }
  foot(s, "案例项目  familie-ba-sak");
  notes(s, "我将面向测试的模型分成两层。以暂停为例，Endpoint 描述这一次请求在什么条件下成功、产生什么状态变化。Business Behavior 复用这些事实，规定暂停后何时可以调整和恢复，以及怎样确认恢复达成。分层后，端点可单独测试和复用，业务层能够表达跨请求的数据和状态依赖。当前提取路线是由 LLM 阅读项目源码并填充该 DSL。",
    [gt + "dsl-contract.md §§ 2–4", gt + "endpoint-facts/definitions/op.http.sett-pa-vent-controller.sett-behandling-pa-vent.yaml",
      multi + "behaviors.yaml:6–1048", "开题报告.pdf §3.1（原始建模目标）"]);
}

{
  const s = page("Behavior 字段与测试规格",
    "等待维护的目标是让同一处理恢复至 UTREDES，并确认原等待记录失活。");
  matrix(s, [
    ["DSL 字段", "提供给测试的信息"],
    ["goal / inputs", "目标、夹具 ID、授权及调整参数"],
    ["requires", "处理活跃且已提交，起始无活跃等待"],
    ["constraints", "写请求用同一 T，调整和恢复追踪同一 W"],
    ["flow", "CALL、DECISION、ACTION 和 END"],
    ["scenarios", "输入变体、预期调用、跳过项与断言"],
    ["evidence", "固定版本的源码或已有测试位置"],
  ], [229, 483], [43, 53, 53, 53, 53, 53, 53], 211, { size: 20 });
  shape(s, "rect", 807, 211, 409, 361, C.soft);
  txt(s, "跨请求值的来源", 830, 232, 362, 36, { size: 26, bold: true, color: C.ink });
  txt(s, "T   处理 ID", 830, 297, 360, 33, { size: 22, bold: true, color: C.blue });
  txt(s, "$behavior.inputs.behandlingId", 830, 337, 370, 29, { font: mono, size: 18 });
  rule(s, 830, 384, 362, C.pale);
  txt(s, "W   暂停后的等待行 ID", 830, 405, 361, 35, { size: 22, bold: true, color: C.teal });
  txt(s, "$steps.pausedState.result.waitRowId", 830, 448, 370, 30, { font: mono, size: 17 });
  txt(s, "由暂停后的读回探针捕获", 830, 502, 361, 32, { size: 19, color: C.dim });
  txt(s, "执行前检查恢复意图指向 T。选择调整时，截止日和原因必须齐全。", 64, 600, 1152, 36,
    { size: 22, bold: true, color: C.ink });
  foot(s, "Behavior  behavior.multi.treatment-wait");
  notes(s, "字段由测试需求决定。requires 提供 Given，constraints 保证不同请求与观测使用正确对象，scenarios 表达可比较的预期。T 来源于夹具。resumeTarget 只表达恢复意图并参与检查。W 来源于暂停成功后的只读探针。调整参数允许省略，选择调整时在首个写请求前检查。正式条目还用 id 和 dslVersion 固定身份，以 review、unresolved 和 evidence 标注审查、待证信息及来源。",
    [multi + "behaviors.yaml:6–236", multi + "behaviors.yaml:370–656",
      multi + "behaviors.yaml:782–1048", multi + "contract-delta.md"]);
}

{
  const s = page("等待维护的 Flow 活动图",
    "暂停成功后先读回并取得 W。选择调整时，读回同一条等待记录后才能恢复。");
  const start = dot(s, 76, 225);
  const guard = node(s, "检查夹具、T 和调整参数", 103, 195, 237, 60, "action");
  const pause = node(s, "POST 暂停 T", 392, 195, 167, 60);
  const readPause = node(s, "读回等待状态\n捕获等待行 W", 611, 195, 222, 60, "read");
  const choose = decision(s, "调整？", 895, 185, 156, 80);
  const adjust = node(s, "PUT 调整 T", 872, 313, 202, 56);
  const readAdjust = node(s, "读回同一 W\n核对期限与原因", 852, 408, 242, 64, "read");
  const merge = shape(s, "diamond", 965, 522, 16, 16, C.white, C.mid, 1.8);
  const resume = node(s, "PUT 恢复 T", 715, 500, 184, 60);
  const readResume = node(s, "读回 T 和 W\n确认恢复与失活", 411, 500, 238, 60, "read");
  const done = dot(s, 353, 530, true);
  const stop = node(s, "终止，0 个 HTTP 请求", 113, 323, 217, 52, "stop");
  wire(s, start, guard, "right", "left");
  wire(s, guard, pause, "right", "left");
  wire(s, pause, readPause, "right", "left");
  wire(s, readPause, choose, "right", "left");
  wire(s, guard, stop, "bottom", "top", { color: C.danger });
  wire(s, choose, adjust, "bottom", "top");
  wire(s, adjust, readAdjust, "bottom", "top");
  wire(s, readAdjust, merge, "bottom", "top");
  elbow(s, choose, "right", [[1140, 225, "left", "bottom"], [1140, 530, "top", "left"]], merge, "right");
  wire(s, merge, resume, "left", "right");
  wire(s, resume, readResume, "left", "right");
  wire(s, readResume, done, "left", "right");
  txt(s, "未通过", 229, 272, 87, 33, { size: 17, color: C.danger });
  txt(s, "是", 986, 270, 40, 30, { size: 17, color: C.ink });
  txt(s, "否", 1070, 190, 40, 29, { size: 17, color: C.ink });
  txt(s, "waitDone", 287, 548, 130, 30, { font: mono, size: 16, align: "center", color: C.teal });
  txt(s, "ACTION READ 使用独立只读事务", 405, 316, 402, 35, { size: 22, bold: true, color: C.teal });
  txt(s, "读回失败、缺值或状态不符时停止。", 405, 356, 402, 35, { size: 20 });
  shape(s, "rect", 64, 603, 1152, 43, C.frost);
  txt(s, "CALL 需同时确认 HTTP 200 和业务 SUCCESS。已确认的终止失败向上传播，成功未确认时停止。", 80, 606, 1120, 36,
    { size: 19, color: C.ink });
  foot(s, "案例  behavior.multi.treatment-wait");
  notes(s, "所有夹具和输入守卫通过后才发送 POST。每个 CALL 先按顺序解析结果，有已确认的终止失败则传播，HTTP 200 且业务 SUCCESS 才能继续。缺少信封、有信封但成功未确认，都到达相应终点。绿色框是 ACTION READ，由测试侧独立读回。选择调整时发 PUT 并校验原行 W，然后汇合到恢复。DECISION 表达这里的一次可选调整，下一页用真实业务例展示 LOOP。",
    [multi + "behaviors.yaml:154–852", multi + "evidence.yaml:6–83", multi + "contract-delta.md"]);
}

{
  const s = page("循环更新资格期间的 Flow 活动图",
    "LOOP 采用 SEQUENTIAL 模式，复用同一处理 ID，按顺序绑定当前期间 ID。");
  const start = dot(s, 77, 259);
  const init = node(s, "快照资格期间列表", 104, 229, 174, 60, "action");
  const remaining = decision(s, "还有期间？", 316, 216, 140, 86);
  const update = node(s, "绑定当前期间\nPUT 更新资格", 504, 226, 220, 66);
  const confirmed = decision(s, "成功？", 773, 216, 144, 86);
  const stop = node(s, "失败或未确认\n停止并保留已达记录", 970, 224, 224, 70, "stop");
  const empty = node(s, "空列表，0 个请求", 106, 363, 172, 55, "stop");
  const validate = node(s, "POST 校验资格", 449, 363, 182, 55);
  const check = node(s, "解码校验响应\n确认已到推导阶段", 675, 358, 202, 65, "read");
  const derive = node(s, "POST 推导结果\n核对应付金额", 931, 358, 226, 65);
  const done = dot(s, 1194, 390.5, true);
  const split = shape(s, "diamond", 379, 383, 14, 14, C.white, C.mid, 1.65);
  wire(s, start, init, "right", "left");
  wire(s, init, remaining, "right", "left");
  wire(s, remaining, update, "right", "left");
  wire(s, update, confirmed, "right", "left");
  elbow(s, confirmed, "top", [[845, 200, "bottom", "left"], [386, 200, "right", "bottom"]], remaining, "top");
  wire(s, confirmed, stop, "right", "left", { color: C.danger });
  wire(s, remaining, split, "bottom", "top");
  wire(s, split, empty, "left", "right", { color: C.danger });
  wire(s, split, validate, "right", "left");
  wire(s, validate, check, "right", "left");
  wire(s, check, derive, "right", "left");
  wire(s, derive, done, "right", "left");
  txt(s, "是，进入下一项", 530, 174, 202, 25,
    { size: 16, align: "center", bold: true, color: C.blue });
  txt(s, "有", 463, 226, 40, 27, { size: 15, color: C.ink });
  txt(s, "否", 927, 226, 41, 27, { size: 15, color: C.danger });
  txt(s, "无", 397, 312, 40, 27, { size: 15, color: C.dim });
  txt(s, "初始为空", 285, 355, 89, 27, { size: 15, color: C.danger });
  txt(s, "已耗尽", 392, 404, 80, 24, { size: 15, color: C.ink });
  txt(s, "校验或阶段观测未确认时，停止在推导之前。", 450, 438, 746, 37,
    { size: 19, color: C.dim });
  callout(s, "两项均成功", "更新第 1 项、更新第 2 项、校验、推导", 64, 518, 554);
  callout(s, "第 2 项被拒绝", "保留两次尝试记录，跳过校验和推导", 662, 518, 554);
  foot(s, "案例  behavior.multi.eligibility-result");
  notes(s, "LOOP 的 over 指向 changes，按传入顺序取快照。SEQUENTIAL 模式下每项绑定自己的期间 ID 并调用同一更新 Endpoint。空集合在 onEmpty 终止。当前项未确认或终止失败时，停止整个行为，保留原始信封和迭代下标。只有非空列表正常耗尽才进入资格校验。随后解码校验响应，确认同一处理到达 BEHANDLINGSRESULTAT，再推导结果并验证应付额。示例第二项失败是下标 1，保留第一项结果和第二项失败，跳过两个 POST。",
    [gt + "dsl-contract.md §4", multi + "behaviors.yaml:4196–5035", multi + "contract-delta.md"]);
}

{
  const s = page("调整后恢复的三请求测试规格",
    "给定有权限的经办人，以及处于 UTREDES 且无活跃等待的处理 T。");
  txt(s, "设置 resumeTarget = T、adjust = true，并给出不同的有效截止日。", 64, 190, 1152, 33,
    { size: 22, color: C.ink });
  matrix(s, [
    ["步骤", "请求与输入", "成功后独立读回的断言"],
    ["暂停", "POST /api/sett-på-vent/{T}\n传初始期限与原因",
      "T 为 SATT_PÅ_VENT，核对等待归属、\n期限和原因，捕获活跃等待行 W。"],
    ["调整", "PUT /api/sett-på-vent/{T}\n传调整期限与原因",
      "T 仍处于等待状态，同一行 W 的\n期限和原因与调整请求一致。"],
    ["恢复", "PUT /api/sett-på-vent/{T}/\nfortsettbehandling",
      "T 恢复为 UTREDES 且无活跃等待。\n另查原行 W 已失活并记录移出等待时间。"],
  ], [110, 445, 597], [44, 88, 88, 88], 245, { size: 22 });
  txt(s, "预期终点  waitDone", 64, 584, 388, 41, { size: 25, bold: true, color: C.teal });
  txt(s, "预期调用顺序  place、adjustWait、resume", 492, 584, 724, 41,
    { size: 23, bold: true, color: C.ink });
  foot(s, "场景  adjustThenResume");
  notes(s, "三个请求使用同一个授权头和同一个处理 T。暂停和调整的请求体使用 frist、årsak。恢复后分开查 T 的活跃等待集合与 W 本身，防止漏掉旧记录仍活跃或错误的时间写入。原行字段 tidTattAvVent 记录移出等待时间。目标由业务成功状态和观测共同确认。现有离线回放使用模拟持久化，独立 HTTP、真实鉴权和独立数据库事务仍待联跑。",
    [multi + "behaviors.yaml:236–852", multi + "behaviors.yaml:874–894", multi + "evidence.yaml:6–83"]);
}

{
  const s = page("分支与反例的测试断言",
    "scenarios 记录应到达的调用、必须跳过的调用和相应的结束结果。");
  matrix(s, [
    ["触发条件", "应到达的 HTTP 请求", "断言与可发现的缺陷"],
    ["不调整", "暂停、恢复", "调整应被跳过，原等待行失活。\n可发现可选步骤被误设为必经步骤。"],
    ["恢复意图指向另一处理", "0 个请求", "首个写入前拒绝。\n可发现不同处理 ID 错误串联。"],
    ["调整期限和原因均未变化", "暂停、调整", "调整失败，跳过恢复，保留暂停信封。\n可发现下游误推进或上游结果被覆盖。"],
    ["暂停无结果信封", "只尝试暂停", "跳过后续写入，暂停效果为 UNKNOWN。\n可发现未确认成功便继续写入。"],
  ], [298, 253, 601], [45, 77, 77, 77, 77], 215, { columnSizes: [20, 22, 22] });
  txt(s, "callTrace 按调用实例保留已达记录，可分别检查上游状态与当前失败。", 64, 600, 1152, 39,
    { size: 22, bold: true, color: C.teal });
  foot(s, "等待维护 Behavior 共声明 10 个离线场景，此处选取 4 个。");
  notes(s, "调整无变化时，服务拒绝调整，恢复不应执行，之前暂停的结果仍可验证。失去暂停结果信封时，网络侧信息不足以确认是否落库，预期效果保持 UNKNOWN。callTrace 为每个已达调用保存独立记录，包括循环实例身份。这里的缺陷是这些断言能够识别的错误类型。",
    [multi + "behaviors.yaml:854–1048", multi + "contract-delta.md §1", multi + "independent-review.md"]);
}

{
  const s = page("DSL 实现与人工 Ground Truth",
    "已在 familie-ba-sak 完成人工源码追踪、Endpoint 标注和多 CALL 行为组装。");
  const figures = [
    [64, "170", "HTTP Endpoint 定义", "另有 39 个后续执行入口定义"],
    [454, "10", "正式多 CALL Behavior", "涉及 19 个去重 HTTP Endpoint"],
    [844, "41", "离线回放场景", "其中 25 个到达至少 2 次 HTTP CALL"],
  ];
  for (const [x, value, label, caption] of figures) {
    rule(s, x, 220, 372, C.mid);
    txt(s, value, x, 232, 372, 92, { size: 71, bold: true, color: C.blue });
    txt(s, label, x, 330, 372, 36, { size: 27, bold: true, color: C.ink });
    txt(s, caption, x, 375, 372, 33, { size: 20, color: C.dim });
  }
  rule(s, 64, 443, 1152);
  const lines = [
    ["实现", "YAML 定义与版本化契约表达语义，Python 检查器核对引用、绑定与离线路径。"],
    ["验证", "独立复审覆盖固定源码、既有测试源码和离线回放。真实 HTTP、鉴权与独立读事务待集成验证。"],
    ["评估基准", "用同一 DSL 对齐 LLM 提取结果与人工 GT，可统计端点、跨请求关系和场景的覆盖。"],
  ];
  for (const [i, [label, value]] of lines.entries()) {
    const y = 463 + i * 50;
    txt(s, label, 64, y, 112, 37, { size: 23, bold: true, color: C.blue });
    txt(s, value, 181, y, 1035, 37, { size: 22, color: C.ink });
  }
  foot(s, "GT  multi-call-v1    /    共享契约 v0.2.8    /    源码 revision 07df01fce919");
  notes(s, "人工基准分成两层，先固定源码和测试证据，逐入口标注语义，再按业务目标组装跨请求流程。入口清册 209 项，含 170 个 HTTP Endpoint 与 39 个 continuation。正式多 CALL 层有 10 个目标、19 个去重端点、13 条有证据的跨请求关系。41 个场景通过检查器，其中 25 个达到至少两个 CALL，13 个达到且成功。CALL 计数来自离线回放。多 CALL v1 独立复审结论是 ACCEPTED_SOURCE_AND_OFFLINE_SCOPE。后续按同一模型与人工基准语义对齐，可评估自动提取覆盖情况。",
    [gt + "reconstruction-progress.yaml", multi + "acceptance.md", multi + "independent-review.md",
      multi + "behaviors.yaml", multi + "contract-delta.md", multi + "check.py"]);
}

await fs.mkdir(stage, { recursive: true });
const candidatePath = path.join(stage, "candidate.pptx");
await (await PresentationFile.exportPptx(deck)).save(candidatePath);
console.log(candidatePath);

if (process.env.DSL_DECK_FINAL === "1") {
  const { finalizePresentation } = await import(pathToFileURL(
    path.join(skill, "container_tools/artifact_tool_utils.mjs"),
  ).href);
  const tableOwners = [2, 5, 6];
  const result = await finalizePresentation({
    workspaceDir: root, candidatePath, finalPath: final,
    pythonExecutable: path.join(runtime, "python/bin/python3"),
    integrityValidatorPath: path.join(skill, "container_tools/inspect_presentation_package_integrity.py"),
    layoutValidatorPath: path.join(skill, "container_tools/inspect_presentation_layout_geometry.py"),
    layoutArgs: [
      "--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit",
      ...tableOwners.flatMap(n => ["--require-native-table-slide", String(n)]),
    ],
    requiredNativeTableOwnerSlides: tableOwners,
    fontPolicy: { basis: "design", families: [font, mono] },
    verifyArtifactToolImport: true,
    receiptPath: path.join(stage, "validation.json"),
  });
  console.log(JSON.stringify(result));
}
