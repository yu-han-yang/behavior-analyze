# 0.2.3 提案：显式源失败集合与可用前缀

日期：2026-10-24。状态：供 parent 审核、实施的具体提案；尚未修改正式契约或定义。范围仅步骤 2，无业务/外部运行，无 PASSED；保留步骤 1 CHANGES_REQUESTED。两个 Forvalter 定义的 REQUIRES_NEW 文案已由 parent 修复，本提案不重复该修改。

推荐采用一个方案：新增可选 `sourceLocal` 值绑定、显式 `FailureCollection` 收集声明、可组合结果的 `failureCollections` 引用，以及失败发生实例身份。使用 `0.2.3`，不增加 step kind、执行根、后台任务或 `$failure` 命名空间。原 `failures: []` 仍是零条本地结构化失败，不是万能隐式 ledger。

下文的登记顺序、collection可用性和结果归一化是拟议的DSL语义，须由正式契约及检查器采用后才生效；不是当前SDK、部署或已有解释器的事实声明。

## 依据与需要解决的问题

已完整阅读当前 [dsl-contract.md](/Users/yangyuhan/behavior-analyze/familie-ba-sak/ground-truth/projects/familie-ba-sak/dsl-contract.md)。相关精确位置为引用/支配与 LOOP.collect：161–182；结果/失败：232–249；效果与失败处理：279–300；兼容迁移：323–329；复合 ACTION：339–347；效果量化：350–356。

源码依据保持独立于旧说明：

- [ForvalterController.kt](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt:149)：批量 149–168、单项 170–191；try 包含 service 与成功集合 add，catch 包含 warn、再次读取 `e.message`、错误 Pair 构造及 add；最终 DTO/ResponseEntity 在 try 外。
- [ForvalterService.kt](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt:210)：210–247 为 service/可发送校验；270–380 为 validator；382–403 为迁移日期 helper。decode271/log275 在 validator try 外，计算276–369 在 try 内，catch370–379 返回 false/id-only。checked Exception guard213/227/245 是之后的新失败。
- [BeregningService.kt](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/beregning/BeregningService.kt:231)：231–237 为 populate→save；287–316 为具体原地变更。远端调用先于这些步骤。
- [EksternTjenesteKaller.kt](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/common/EksternTjenesteKaller.kt:35)：35–50 捕获 Exception 并重抛映射结果；82–136 保留已知异常或构造 IntegrasjonException。包装/重抛不能把同一失败算两次。
- [ØkonomiKlient.kt](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt:42)：42–50 明确调用 kallEksternTjenesteRessurs，callback49 调用 postForEntity；因此上项是这条路径的实际 helper，而非仅相似的其它重载。

当前契约要求保留失败，但未定义任意重复迭代失败列表的收集、失败中途退出时的前缀可见性，亦未给出 catch 参数读取方式。0.2.2 的量化仅适用于 effectDisposition，不可直接复制到 failures。

## 可直接纳入正式契约的规则

### 1. catch 参数通过源局部读取进入已有引用空间

允许 `{sourceLocal: e}` 这一新增值形式，仅用于 SOURCE_CATCH 对应 `onFailure.flow` 的第一个直接子 ACTION，且该 ACTION 必须 `action: READ`。`e` 必须与 handlerEvidence 定位的真实 catch 参数名称一致；源参数类型必须可定位。它读取当前匹配 catch 的局部值，不调用 SDK，不合成业务变量，不读取失败步骤的 result。

```yaml
- id: readControllerException
  kind: ACTION
  action: READ
  target: Read actual ForvalterController catch parameter e by identity
  with:
    value: {sourceLocal: e}
  result:
    exception: {type: Exception, nullable: false}
  evidence:
    - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
      handler: sendKorrigertUtbetalingsoppdragForBehandlinger catch
      lines: {start: 157, end: 165}
```

随后源代码的 warn/message/Pair ACTION 使用 `$steps.readControllerException.result.exception`。`e.message` 的读取必须是后续有源码证据的 ACTION/transform，不提前并入这个纯局部引用读取：两次实际 message 读取分别位于 warn158 和 Pair162，不能未经证据合并。

此结果只在所属 catch flow 及其嵌套块可见。允许通过包围 ACTION 已声明的 caught 返回值显式输出诊断字符串/业务返回值；不允许异常对象引用直接逸出 catch、进入正常分支、另一迭代、另一个 handler 或另一个执行根。嵌套 catch 的同名 `e` 属于最近的真实源 catch；两个 READ 的 step id 仍须全根唯一。

PROPAGATE/FRAMEWORK_HANDLER 不可使用 sourceLocal；没有源 catch 的失败处理不可伪造 `e`。这项局部绑定不会创建 failure event。
纯参数身份读取本身不引入源码不存在的可抛调用；缺参数、错误类型或越界读取属于静态定义错误，不能模拟为业务运行中的新异常。

### 2. 原有结构化 failure 的一次发生身份

迁移定义中，每个实际新失败在最内层、可定位的源产生步骤的 `onFailure.result.failures` 中声明。缺少可见 SDK 实现时，以实际调用边界作为源产生步骤，保留异常细节 UNKNOWN，不假造库内部源步骤。

现有 `kind/reason/step/exception/propagation/evidence` 保持必需。可选增加 `occurrence`；0.2.3 收集到的元素必须具有它：

```yaml
occurrence:
  definitionRef: op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandlinger
  stepId: checkPrevious
  iterations:
    - {loopId: resendEach, index: 1}
  ordinal: 0
```

这是规范化结果示例，定义作者不写实际运行 index/ordinal 常量来预设发生次数。评估器在事件真实发生时生成：

1. `definitionRef` 指当前执行根定义；`stepId` 等于已有 `failure.step` 的实际产生步骤。
2. `iterations` 包含真实外围 LOOP 从外到内的当前 index；没有循环用 `[]`。单次请求即一个执行实例；若结果跨请求保存，外部记录另行携带真实根 execution identity，不能将两次请求合并。
3. `ordinal` 是此根内新失败事件的单调顺序号，从 0 开始，仅新事件递增。它是分析身份，不是业务字段、线程同步或幂等承诺。
4. 同一个活跃失败传播经过重抛、源 catch、common wrapper 映射及框架转换时沿用同一 occurrence；不得因处理边界多了就新建事件。已知 wrapper/cause 关系在源映射步骤描述，不能无证据把两个独立失败合并。
5. validator 捕获完原异常并正常返回后，guard227 真正执行新的 `throw Exception`，是新的 ordinal，即使两次 message 恰好相同。
6. catch flow 的 warn/addFailure 又抛异常，是新 occurrence；原异常仍存在。若同一 Throwable 对象在先前传播结束后被源代码重新作为独立失败抛出，按新的源执行发生记录；不可按对象地址在整根全局去重。

事件在源步骤失败、该最内层 `onFailure` 被选择时产生，先于 `onFailure.flow`，不等待 warn/addFailure 成功。由此 handler 首项之后失败仍保留进入 catch 的原事件。该登记只解释显式 failure 声明，不改变源控制流或产生业务效果。

祖先 PROPAGATE/SOURCE_CATCH 的结果引用已有 collection；不重复声明一条 origin 在祖先的「新异常」。静态检查须拒绝把同一传播重标到 catch step 作为新 origin。一个源失败同时包含独立技术/业务诊断时须解释是否确有两个事件；不能靠复制两条同义诊断增加 occurrence。

### 3. typed FailureCollection：显式源选择与前缀

在原 LOOP.collect 内允许以下专门类型；复合 ACTION 可选增加同一 `collect` 字段，仅接受此 FailureCollection 形式。旧 LOOP 的业务 value/condition/order/失败策略完全不变。

```yaml
collect:
  caughtFailures:
    type: FailureCollection
    sources: [checkPrevious, cannotCorrectThrow, controllerWarn, addFailure]
    availability: REACHED_PREFIX
result:
  caughtFailures:
    type: FailureCollection
    nullable: false
```

规范约束：

- `sources` 是非空、无重复的实际源 step id 列表。每个源必须在 collector 的真实词法子树中，或等于 owner 的实际自身失败产生步骤；必须定位到有结构化 `onFailure.result.failures` 的发生槽。列表不隐含「任意异常」，不接受字符串通配符、整个请求隐式扫描或未声明 event。
- source 的 onFailure 若只是传播已存在事件，不再次发射；collector 按 occurrence 收入这个实际声明所描述的发生，重复观察保留一份。collector 只汇集已确认失败，不生成新失败，也不以 Pair/ID/message 去重。
- collector 按实际新失败 ordinal 排序；迭代输入顺序只是源码顺序依据，不取代真实失败顺序。此版本限 SEQUENTIAL owner/来源；PARALLEL 的时序/取消快照需另有证据与规范，不默认适用。
- 初始化：owner 开始执行时、其 with/over 求值前，显式建立空 collection。owner 未被调度时没有 collection，`exists` 为 false。输入/over 失败若也需要记录，必须列出对应真实产生步骤的声明；单有初始化不创造 failure。
- collector 身份为 owner 静态 id 加其真实外围循环迭代键。循环 body 内的 controllerTry 每项各有一个 tryFailures；跨项只能引用显式 LOOP 或根 collector。sources 指向 LOOP 子树时，收集其所有实际被执行的迭代实例，保持每条 occurrence 的完整 iterations，不从重复业务 ID 反推实例。
- `availability: REACHED_PREFIX` 的 collection 自初始化后可引用；每个已发生且来源匹配的事件立即追加，不等本项、整个 LOOP 或包围 ACTION 正常返回。读取产生不可变快照，之后事件不会倒写此前信封。
- 正常零项得到 `[]`；首项前没有失败即空列表，不创建虚拟 item 或 exception。REACHED_PREFIX 不是预生成未来循环实例。
- 当 body 因未捕获 Error、catch-handler failure 或异常退出时，前缀含已完成项、已捕获但未导致 body 失败的事件，以及当前未完成项已经产生的事件；未执行项贡献零条。
- 正常 BREAK/CONTINUE 也保留其之前的实际事件；不会把 clear(correctedPeriods) 或 Set 去重误解释成清除失败历史。
- 这是对既有 `$steps.owner.result.collectionName` 引用的有限兼容补充：只有声明了 REACHED_PREFIX 且匹配类型的 collection 在 owner 未完成/失败时可见。owner 的业务 return、DTO、正常 save result、collect 的普通业务值仍不可读取。不得扩大成「失败步骤都有 result」。
- owner 自身的 PROPAGATE onFailure 可以引用自身已初始化的 collection，先登记当前真正的新失败再求 result 信封；这不是循环值依赖。禁止 collection sources 依赖 collection 内容或其它 collection 作为 event emitter。
- 外层读内层前缀仍需词法路径支配；内层 owner 未执行时必须使用 exists 分支，或在更外层声明覆盖同一实际 sources 的 collector。后者是显式声明，不自动出现。

FailureCollection 的元素是现有 structured failure + occurrence。它不是 Exception 对象列表，也不是 wire DTO 的 PairSet。类型转换不得吞掉 ordinal 或以 treatmentId 代替 iterations。

### 4. 最终信封显式组合

在可组合 result 信封新增可选 `failureCollections`：

```yaml
result:
  http: {status: 200, bodyPresent: true}
  business: {status: BUSINESS_FAILURE, code: SOME_ATTEMPTS_FAILED, meaning: Source DTO has reported failures}
  background: {status: NOT_APPLICABLE, continuationRefs: []}
  failures: []
  failureCollections:
    - {ref: "$steps.resendEach.result.itemFailures"}
    - {ref: "$steps.controllerBody.result.requestFailures"}
  effectDisposition: []
```

规范化时将本地 `failures` 与每个显式引用 collection 的当前快照合并，按 ordinal 排序，只合并重复 occurrence 的同一事件；同一 occurrence 内容/归属冲突是定义错误，不是后者覆盖前者。新的本地结构化 failure 在实际失败路径发生时须按同一身份规则规范化；正常 END 不凭一条静态对象创建未发生异常。

规范化后的 `result.failures` 是完整列表，`failureCollections` 是声明式来源，不是另一个 HTTP body 字段。`failures: []` + 非空 collection 引用保留失败；`failures: []` 且无引用仍表示明确零条，检查器不得偷偷补全。每个末端结果/PROPAGATE 结果必须经「failure coverage」检查覆盖该路径所有已经产生的事件，不能只在 happy END 引用 collection。

原 effectDisposition 保持独立；0.2.2 quantification 继续只在那里使用。FailureCollection 不得携带 `$quantifiers` 或 effect quantification。业务 Set 可以按照源代码去重，failure/event 和效果实例集合不能随之去重。

## 两个定义的完整聚合迁移示例

以下是可以机械展开为正式定义的完整**迁移配方**，不是新增简化 Endpoint 或跨定义 serviceRef。精确修改现有两个定义的 source 子树，其详细 calculations、guards、effects、inputs/outputs、unresolved 保留；不把源码 flow 换成这里的摘要。所有新增 sourceLocal/collect/failureCollections 在采用前要求正式 0.2.3 条款存在。

### 公共源子树与事件槽展开

对两个定义分别执行，id 在各自根内唯一，不跨根引用：

1. 将实际 validator decode/checkNoOrder/log275 保持在 calculation try 外；caseId/activation 读取放回计算 try 内的源位置。
2. `checkCaughtCalculations.flow` 保留全部当前 detailed source 子步骤。`onFailure[0]` 仅捕获其中传出的 Exception，排除 Error；在其 flow 开头插入 `readValidationException` READ `{sourceLocal: e}`，后续 `validationWarnMessage` 读取其 message，`validationWarn` 执行源 warn371–374，`validationFallback` 构造 false/id-only DTO375–378。正常与 caught result 显式绑定到 checkResult，不能读取未产生的 checkCheckedResult。
3. 把现有 itemTransaction 放到新的 controllerTry ACTION.flow 首项，`addSuccess` 放第二项。不扩大服务事务；controllerTry 对应实际 Controller try154–157/177–180。将原 Controller SOURCE_CATCH 从事务节点移到 controllerTry。
4. 在每个源产生步骤的 `onFailure` 建立合法 structured failure 槽；只在该步骤确实新失败时生效。低层 PROPAGATE 保持传播语义，不造源 catch。必须覆盖：所有 service/validator 源 READ/COMPUTE/SYNC_CALL/WRITE/真实 log、实际 raise、事务自己的 commit/exit 失败、Controller 集合 add、catch message/warn/Pair、最终 response construction。常见源槽位置表如下。

| 源槽 | 产生证据 | 失败处理与消费者 |
|---|---|---|
| benefit、inactiveThrow | Service212–213 | read 失败/checked active guard；Controller catch，不进入计算 |
| checkDecode、validationEntryLog | Service271、275 | 在 validator catch 外；Controller catch |
| checkCurrentGrants、checkPrevious、checkPreviousGrants、checkKeys 内计算、migration READ/计算、checkStopChains、checkPeriods 内复制/日志、checkCheckedResult | Service277–369，migration382–403 | Exception 经 validator catch→fallback；Error 继续传播 |
| validationWarnMessage、validationWarn、validationFallback | Service371–378 | 原 catch 自身不再捕获它们的失败；Exception 可到 Controller catch |
| viability/checked mismatch、cannotCorrectThrow、beforePostLog | Service215–219、245、227 | checked guards 是原失败处理完成后的新 event |
| postCorrected、postReturnedLog、populate、saveCorrected、itemTransaction 自身 commit/exit | Service220–225、Beregning235–236 | 保留 acknowledged remote effects 与 local outcome；Controller Exception catch |
| remoteUri、remoteEntryLog、remoteCallback、remoteResourceExtract、remoteSuccessLog、mapping日志/message/构造 | ØkonomiKlient43/49、EksternTjenesteKaller41/44–48/82–136 | entry log在远端helper try外，callback/提取/success log在try内；mapping handler自身失败保留原事件并新增当前事件 |
| addSuccess | Controller156/179 | 在 service transaction exit 后；仍在 Controller catch 范围内 |
| controllerWarnMessage、controllerWarn、failureMessage、makeFailurePair、addFailure | Controller158–164/181–187 | 原 catch 参数读取结果支配；新失败逃逸同一个 catch |
| initialize、finalResponse | Controller151–152/175–176、167/190 | try 外；不虚构 harFeil insertion |

源步骤 ID 以各定义最终详细 flow 为准：collector 生成器展开表中每个实际源 step 的 ID，不能只把 `checkKeys` 外壳当已读完的所有内部步骤。验证器必须核对最内层失败槽与 `sources` 完整集合，排除单纯重传播节点。原 ID 继续使用，新增 ID 按表命名；新增逐源槽不是新增业务动作。

真实 common helper 的 catch 参数名为 `exception`（47），其首 READ 使用 `{sourceLocal: exception}`。正常映射并在48重抛沿用既有 occurrence；handleException 内日志90–106或 message124/构造126–135实际失败才产生新事件。postForEntity不可见SDK内部以callback调用边界保留UNKNOWN；不能补写SDK内部catch。common helper 的上述源槽也必须展开入 E，不能用一个 postCorrected event同时吞掉「远端原失败＋mapping自身新失败」。

每个低层源槽使用这种完整信封形状；source 所允许的实际失败类型/原因逐项填入，不使用 TECHNICAL_OR_BUSINESS：

```yaml
onFailure:
  - when:
      predicate: SourcePreviousTreatmentSelectionFails
      args: []
      evidence:
        - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt
          handler: validerOpphørsdatoIUtbetalingsoppdrag
          lines: {start: 282, end: 285}
    handling: PROPAGATE
    handlerEvidence: []
    result:
      http: {status: NOT_APPLICABLE, bodyPresent: NOT_APPLICABLE}
      business: {status: UNKNOWN, code: VALIDATION_INCOMPLETE, meaning: Previous treatment selection failed}
      background: {status: NOT_APPLICABLE, continuationRefs: []}
      failures:
        - kind: TECHNICAL
          reason: Cannot read/select required prior implemented treatment
          step: checkPrevious
          exception: Exception
          propagation: Actual Exception reaches validator catch; Error takes its separate propagating path
          evidence:
            - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterService.kt
              handler: validerOpphørsdatoIUtbetalingsoppdrag
              lines: {start: 282, end: 285}
      effectDisposition: []
    control: {kind: PROPAGATE_FAILURE}
```

这里 `Exception` 分支与 Error 分支必须分别匹配；如源库细节无法确定，Error 原槽可记录实际调用边界/Throwable 范围并标明 subtype UNKNOWN，不允许把 Error 塞进 Controller Exception catch。failure occurrence 在原槽规范化时生成。

### 公共 Controller catch：完整 flow 与出错边界

两个定义各自完整插入下述 handler。单项 handlerEvidence 改为170–191；message/Pair 的源表达式保持各自原文。例中故意把两次 `e.message` 分开，并且不在 readException 中预读 message。

```yaml
onFailure:
  - when:
      predicate: ControllerTryRaisesException
      args: []
      evidence:
        - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
          handler: sendKorrigertUtbetalingsoppdragForBehandlinger
          lines: {start: 154, end: 165}
    handling: SOURCE_CATCH
    handlerEvidence:
      - path: src/main/kotlin/no/nav/familie/ba/sak/internal/ForvalterController.kt
        handler: catch e
        lines: {start: 157, end: 165}
    flow:
      - id: readControllerException
        kind: ACTION
        action: READ
        target: Read source catch e by identity
        with: {value: {sourceLocal: e}}
        result: {exception: {type: Exception, nullable: false}}
      - id: controllerWarnMessage
        kind: ACTION
        action: READ
        target: Read actual exception.message for warn interpolation
        with: {exception: {ref: "$steps.readControllerException.result.exception"}}
        result: {message: {type: String, nullable: true}}
      - id: controllerWarn
        kind: ACTION
        action: COMPUTE
        target: secureLogger.warn at source158 with message and exception
        with:
          message: {ref: "$steps.controllerWarnMessage.result.message"}
          exception: {ref: "$steps.readControllerException.result.exception"}
      - id: failureMessage
        kind: ACTION
        action: COMPUTE
        target: Read exception.message again and use exact source Elvis fallback for current treatmentId
        with:
          exception: {ref: "$steps.readControllerException.result.exception"}
          treatmentId: {ref: "$loop.resendEach.item"}
        result: {message: {type: String, nullable: false}}
      - id: makeFailurePair
        kind: ACTION
        action: COMPUTE
        target: Pair current treatmentId with source failure message
        with:
          treatmentId: {ref: "$loop.resendEach.item"}
          message: {ref: "$steps.failureMessage.result.message"}
        result: {pair: {type: 'Pair<Long,String>', nullable: false}}
      - id: addFailure
        kind: ACTION
        action: COMPUTE
        target: harFeil.add current Pair; source Set deduplication only
        with: {pair: {ref: "$steps.makeFailurePair.result.pair"}}
    result:
      http: {status: NOT_APPLICABLE, bodyPresent: NOT_APPLICABLE}
      business: {status: UNKNOWN, code: ITEM_CAUGHT_EXCEPTION, meaning: Source handler attempts to record failure}
      background: {status: NOT_APPLICABLE, continuationRefs: []}
      failures: []
      failureCollections:
        - {ref: "$steps.controllerTry.result.tryFailures"}
      effectDisposition: []
    control: {kind: NEXT}
```

上例为批量实例，当前项引用 `$loop.resendEach.item` 在真实item catch中仍可见；单项实例将这两个引用替换为 `$endpoint.inputs.treatment`。不从失败controllerTry的普通result读取参数。SOURCE_CATCH 第一 READ/evidence 必需；其余 ACTION evidence 根据表逐项补齐到源行，低层原槽按上述规则全部展开。

catch 信封在 handler 结束或其失败时读取 tryFailures；需要明确把 handler 子步骤也纳入 collector，所以初始原失败及后来的 warn/addFailure event 都在其前缀。`control NEXT` 只在 flow 正常耗尽后生效。任何 handler step 的低层 PROPAGATE 不匹配回这个已进入的 catch；其异常向外传播。

### 单项：完整外层结构与所有出口

给 `op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandling` 的既有详细源流作如下机械包装。`singleRequest` 是该实际 Controller 同步方法的 ACTION.flow，不添加源 catch。`requestFailures.sources` 是公共源表展开的**全部** source-origin 槽，包含 try 内/handler 内/最终 wrapper；`tryFailures.sources` 则严格取其中 controllerTry 子树部分。

```yaml
dslVersion: 0.2.3
flow:
  - id: singleRequest
    kind: ACTION
    action: COMPUTE
    target: ForvalterController.sendKorrigertUtbetalingsoppdragForBehandling source method
    with:
      treatment: {ref: "$endpoint.inputs.treatment"}
      version: {ref: "$endpoint.inputs.version"}
    collect:
      requestFailures:
        type: FailureCollection
        sources: [initialize, benefit, inactiveThrow, checkDecode, validationEntryLog, checkPrevious, cannotCorrectThrow, validationWarnMessage, validationWarn, validationFallback, beforePostLog, postCorrected, postReturnedLog, populate, saveCorrected, itemTransaction, addSuccess, controllerWarnMessage, controllerWarn, failureMessage, makeFailurePair, addFailure, finalResponse]
        availability: REACHED_PREFIX
    result:
      requestFailures: {type: FailureCollection, nullable: false}
    flow:
      - id: initialize
        kind: ACTION
        action: COMPUTE
        target: Construct source mutable success and failure sets
        with: {}
      - id: controllerTry
        kind: ACTION
        action: COMPUTE
        target: Actual source try177-180, service plus addSuccess
        with:
          treatment: {ref: "$endpoint.inputs.treatment"}
          version: {ref: "$endpoint.inputs.version"}
        collect:
          tryFailures:
            type: FailureCollection
            sources: [benefit, inactiveThrow, checkDecode, validationEntryLog, checkPrevious, cannotCorrectThrow, validationWarnMessage, validationWarn, validationFallback, beforePostLog, postCorrected, postReturnedLog, populate, saveCorrected, itemTransaction, addSuccess, controllerWarnMessage, controllerWarn, failureMessage, makeFailurePair, addFailure]
            availability: REACHED_PREFIX
        result:
          tryFailures: {type: FailureCollection, nullable: false}
        flow:
          - id: itemTransaction
            kind: TRANSACTION
            manager: UNKNOWN default configured manager
            propagation: REQUIRES_NEW
            scope: Actual ForvalterService211-229 invocation only
            begin: Cross-bean method interception if configured
            commit: Independent transaction completion; suspend rather than join any existing outer transaction
            rollback: Default checked Exception differs from RuntimeException/Error; actual configuration and exit outcome retained UNKNOWN
          - id: addSuccess
            kind: ACTION
            action: COMPUTE
            target: Source179 iverksattOk.add treatmentId after service/proxy normal return
            with: {treatmentId: {ref: "$endpoint.inputs.treatment"}}
      - id: finalResponse
        kind: ACTION
        action: COMPUTE
        target: Source190 construct SendUtbetalingsoppdragPåNyttResponse and ResponseEntity.ok from source sets
        with: {}
      - id: responseEnd
        kind: END
        result:
          http: {status: 200, bodyPresent: true}
          business: {status: UNKNOWN, code: SOURCE_SET_RESULT, meaning: Bind SUCCESS or BUSINESS_FAILURE from source sets without discarding technical failure diagnostics}
          background: {status: NOT_APPLICABLE, continuationRefs: []}
          failures: []
          failureCollections:
            - {ref: "$steps.singleRequest.result.requestFailures"}
          effectDisposition: []
    onFailure:
      - when:
          predicate: ActualSourceFailureEscapesSingleControllerMethod
          args: []
        handling: PROPAGATE
        handlerEvidence: []
        result:
          http: {status: UNKNOWN, bodyPresent: UNKNOWN}
          business: {status: UNKNOWN, code: REQUEST_ABORTED, meaning: Source failure escapes; previous independent effects remain}
          background: {status: NOT_APPLICABLE, continuationRefs: []}
          failures: []
          failureCollections:
            - {ref: "$steps.singleRequest.result.requestFailures"}
          effectDisposition: []
        control: {kind: PROPAGATE_FAILURE}
```

此块是完整**外层聚合结构**，不是可以替代原定义的缺 body Endpoint：实施时必须给 itemTransaction.body 放回原详细 service 节点；controllerTry.onFailure 插入上面的完整真实 catch；所有 ACTION 的 evidence/低层原槽及动态 sets 绑定由公共表机械展开；sources 补齐所有 detailed validator 子源（示例列表只列公共表中的代表 ID，未展开条目不能被算成已验证）。effectDisposition 从原定义按真实边界保留，不能实际写成空清除。`responseEnd.business` 在实际迁移中必须用源 Set 非空条件展开明确 DECISION 的成功/失败 END；两者都引用 requestFailures。这些是确定展开规则，不是可选择的另一方案。

为了避免「示例看似完整但隐藏遗漏」，验收要求使用公共表生成精确 emitters 集合 E，证明 sources==E；缺任一个实际 source-origin 声明/引用时拒绝迁移。根 onFailure 自身只是传播当前异常，不登记第二条「request aborted」事件。

### 批量：完整循环收集、当前失败与根出口

`op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandlinger` 使用与单项完全相同的 controllerTry/service 源子树；在 bulk 实例中将单项 treatment ref 换为 `$loop.resendEach.item`，version 换为 `{literal: 1}`，源行换成149–168，保留现有 detailed service body。

```yaml
dslVersion: 0.2.3
flow:
  - id: bulkRequest
    kind: ACTION
    action: COMPUTE
    target: Actual ForvalterController bulk source method150-167
    with: {treatments: {ref: "$endpoint.inputs.treatments"}}
    collect:
      requestFailures:
        type: FailureCollection
        sources: [initialize, benefit, inactiveThrow, checkDecode, validationEntryLog, checkPrevious, cannotCorrectThrow, validationWarnMessage, validationWarn, validationFallback, beforePostLog, postCorrected, postReturnedLog, populate, saveCorrected, itemTransaction, addSuccess, controllerWarnMessage, controllerWarn, failureMessage, makeFailurePair, addFailure, finalResponse]
        availability: REACHED_PREFIX
    result:
      requestFailures: {type: FailureCollection, nullable: false}
    flow:
      - id: initialize
        kind: ACTION
        action: COMPUTE
        target: Actual source151-152 mutable sets, not occurrence ledger
        with: {}
      - id: resendEach
        kind: LOOP
        over: {ref: "$endpoint.inputs.treatments"}
        item: treatment
        index: index
        mode: SEQUENTIAL
        collect:
          itemFailures:
            type: FailureCollection
            sources: [benefit, inactiveThrow, checkDecode, validationEntryLog, checkPrevious, cannotCorrectThrow, validationWarnMessage, validationWarn, validationFallback, beforePostLog, postCorrected, postReturnedLog, populate, saveCorrected, itemTransaction, addSuccess, controllerWarnMessage, controllerWarn, failureMessage, makeFailurePair, addFailure]
            availability: REACHED_PREFIX
        result:
          itemFailures: {type: FailureCollection, nullable: false}
        onEmpty: {flow: [], meaning: Source returns two empty sets and zero failure events}
        exit: {normal: Exhaust input occurrences, early: Only actual escaping failure stops further input processing}
        onItemFailure:
          handling: PROPAGATE
          completed: Earlier caught events and independent transaction/remote effects retained
          remaining: Source loop aborts on Error or escaping catch-handler failure
          result:
            http: {status: NOT_APPLICABLE, bodyPresent: NOT_APPLICABLE}
            business: {status: UNKNOWN, code: ITEM_ABORTED, meaning: Failed current item does not produce a normal business result}
            background: {status: NOT_APPLICABLE, continuationRefs: []}
            failures: []
            failureCollections:
              - {ref: "$steps.resendEach.result.itemFailures"}
            effectDisposition: []
      - id: finalResponse
        kind: ACTION
        action: COMPUTE
        target: Source167 DTO and ResponseEntity.ok from actual sets, outside item try
        with: {}
      - id: responseEnd
        kind: END
        result:
          http: {status: 200, bodyPresent: true}
          business: {status: UNKNOWN, code: SOURCE_SET_RESULT, meaning: Use source-set DECISION for final success versus reported failures}
          background: {status: NOT_APPLICABLE, continuationRefs: []}
          failures: []
          failureCollections:
            - {ref: "$steps.bulkRequest.result.requestFailures"}
            - {ref: "$steps.resendEach.result.itemFailures"}
          effectDisposition: []
    onFailure:
      - when:
          predicate: ActualSourceFailureEscapesBulkControllerMethod
          args: []
        handling: PROPAGATE
        handlerEvidence: []
        result:
          http: {status: UNKNOWN, bodyPresent: UNKNOWN}
          business: {status: UNKNOWN, code: REQUEST_ABORTED, meaning: No source final wrapper; actual prior failures and effects survive}
          background: {status: NOT_APPLICABLE, continuationRefs: []}
          failures: []
          failureCollections:
            - {ref: "$steps.bulkRequest.result.requestFailures"}
          effectDisposition: []
        control: {kind: PROPAGATE_FAILURE}
```

实施时 `resendEach.body` 完整放入公共 controllerTry/service 子树及其 catch；sources 同样展开 E。root collector 显式包含同一 item-origin 集合和根 wrapper 源槽，所以初始化之后任何失败路径都只需一个受支配的根 prefix ref。正常 END 同时引用 LOOP collection 展示其真实聚合；两处对同一 occurrence 的观察只输出一份。Error/handler failure 中途退出时只引用必定已初始化的 bulkRequest collection，避免未进入 resendEach 时读取其不存在的 result。

两个实例的 detailed source body 不能因这份提案而被删减。本提案不创建正式 Endpoint、Behavior 或 candidate；以上实例给出全部聚合/handler/出口规则，具体原始 service 子树保持唯一正式定义权威。

### 完整文档展开函数：两定义分别产生一份完整结果

上面的 YAML 是新增边界的阅读投影；下面给出完整聚合迁移函数，直接保留已源修的整个定义，而非用缺body的投影替换它。前提是 owner0 已完成 ordinary 源修：真实 controllerTry、catch首READ、低层structured failure槽、计算绑定、finalResponse与明确终端business分支。前提不满足即报错，不静默生成看似完成的文档。此函数是提案内的可复核示例，**未在当前工作树运行或写出定义**。

```python
from copy import deepcopy

SINGLE = "op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandling"
BULK = "op.http.forvalter-controller.send-korrigert-utbetalingsoppdrag-for-behandlinger"
REQUIRED_FAILURE_KEYS = {"kind", "reason", "step", "exception", "propagation", "evidence"}

def unique_nodes(value):
    seen = set()
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, (dict, list)):
            if id(item) in seen:
                continue
            seen.add(id(item))
        if isinstance(item, dict):
            yield item
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)

def steps_in(value):
    # Source transaction context/effect metadata may also contain id/kind;
    # only descend through executable-flow positions.
    found = {}
    def visit(seq):
        for step in seq:
            ident = step["id"]
            if ident in found:
                raise ValueError("duplicate executable step: " + ident)
            found[ident] = step
            for key in ("flow", "body", "then", "else"):
                if isinstance(step.get(key), list):
                    visit(step[key])
            for case in step.get("cases", []):
                visit(case.get("flow", []))
            default = step.get("default")
            if isinstance(default, dict):
                visit(default.get("flow", []))
            for handler in step.get("onFailure", []):
                visit(handler.get("flow", []))
            item_failure = step.get("onItemFailure")
            if isinstance(item_failure, dict):
                visit(item_failure.get("flow", []))
            empty = step.get("onEmpty")
            if isinstance(empty, dict):
                visit(empty.get("flow", []))
    visit(value)
    return found

def origins(seq):
    result = []
    for ident, step in steps_in(seq).items():
        declares_origin = False
        for handler in step.get("onFailure", []):
            for failure in handler.get("result", {}).get("failures", []):
                if not REQUIRED_FAILURE_KEYS <= failure.keys():
                    raise ValueError("ordinary failure schema not corrected: " + ident)
                if failure["kind"] not in ("BUSINESS", "TECHNICAL"):
                    raise ValueError("invalid failure kind: " + ident)
                if failure["step"] == ident:
                    declares_origin = True
                else:
                    # No copied current-error entry on parent catches.
                    # Retention must use a typed collection, not duplicate origins.
                    raise ValueError("failure copied across propagation boundary: " + ident)
        if declares_origin:
            result.append(ident)
    return result

def add_collector(owner, name, source_ids):
    if not source_ids:
        raise ValueError("expected nonempty explicit origin coverage")
    owner.setdefault("collect", {})[name] = {
        "type": "FailureCollection",
        "sources": list(source_ids),
        "availability": "REACHED_PREFIX",
    }
    owner.setdefault("result", {})[name] = {
        "type": "FailureCollection", "nullable": False,
    }

def add_ref(envelope, reference):
    refs = envelope.setdefault("failureCollections", [])
    entry = {"ref": reference}
    if entry not in refs:
        refs.append(entry)

def expand_failure_aggregation(source_repaired_doc, source_complete_origin_ids,
                               root_escape_effect_disposition):
    doc = deepcopy(source_repaired_doc)  # preserve original metadata/body/effects
    ident = doc["id"]
    if ident not in (SINGLE, BULK):
        raise ValueError("only these two reviewed source cases are in scope")
    controller_seq = list(doc["flow"])
    # Preserve already-source-reviewed global security entry outside the
    # actual Controller method wrapper; do not turn it into a new source try.
    security = []
    while controller_seq and controller_seq[0]["id"] == "security":
        security.append(controller_seq.pop(0))
    nodes = steps_in(controller_seq)
    for required in ("controllerTry", "finalResponse", "addSuccess",
                     "readControllerException", "checkPrevious", "cannotCorrectThrow"):
        if required not in nodes:
            raise ValueError("ordinary source repair is prerequisite: " + required)
    ctrl = nodes["controllerTry"]
    if ctrl.get("kind") != "ACTION" or not ctrl.get("flow"):
        raise ValueError("source Controller try must be a compound ACTION")
    if [x["id"] for x in ctrl["flow"]] != ["itemTransaction", "addSuccess"]:
        raise ValueError("Controller try must include service transaction then addSuccess")
    source_catches = [h for h in ctrl.get("onFailure", [])
                      if h.get("handling") == "SOURCE_CATCH"]
    if len(source_catches) != 1:
        raise ValueError("expected exactly one source Exception catch")
    catch_flow = source_catches[0].get("flow")
    first = catch_flow[0] if isinstance(catch_flow, list) and catch_flow else None
    if not first or first.get("id") != "readControllerException":
        raise ValueError("catch parameter READ must be first")
    if first.get("action") != "READ" or first.get("with", {}).get("value") != {"sourceLocal": "e"}:
        raise ValueError("invalid source catch parameter binding")

    # Exact E inventory and escaping effect disposition are independently
    # source-reviewed inputs to this recipe, not new fields in the DSL.
    all_origins = origins(controller_seq)
    expected = list(source_complete_origin_ids)
    if len(expected) != len(set(expected)) or set(all_origins) != set(expected):
        raise ValueError("explicit source-origin coverage differs from reviewed E")
    if not isinstance(root_escape_effect_disposition, list) or not root_escape_effect_disposition:
        raise ValueError("source-proven escaping effect disposition is required")
    for disposition in root_escape_effect_disposition:
        if not {"effectRef", "state", "when", "reason", "evidence"} <= disposition.keys():
            raise ValueError("incomplete escaping effect disposition")
    try_origins = origins([ctrl])
    add_collector(ctrl, "tryFailures", try_origins)
    root_id = "bulkRequest" if ident == BULK else "singleRequest"
    root = {
        "id": root_id, "kind": "ACTION", "action": "COMPUTE",
        "target": doc["source"]["handler"] + " actual synchronous source method",
        "with": ({"treatments": {"ref": "$endpoint.inputs.treatments"}}
                 if ident == BULK else {
                     "treatment": {"ref": "$endpoint.inputs.treatment"},
                     "version": {"ref": "$endpoint.inputs.version"}}),
        "evidence": [deepcopy(doc["source"])],
        "flow": controller_seq,
    }
    add_collector(root, "requestFailures", all_origins)
    root_ref = "$steps." + root_id + ".result.requestFailures"
    if ident == BULK:
        loop = nodes.get("resendEach")
        if not loop or loop.get("kind") != "LOOP" or loop.get("mode") != "SEQUENTIAL":
            raise ValueError("expected original sequential source input loop")
        add_collector(loop, "itemFailures", origins(loop["body"]))
    # Every actual internal failure/terminal envelope explicitly retains
    # initialized root prefix.  Ordinary ACTION return schemas are excluded.
    for mapping in unique_nodes(controller_seq):
        result = mapping.get("result")
        if isinstance(result, dict) and {"http", "business", "failures"} <= result.keys():
            add_ref(result, root_ref)
            if ident == BULK and mapping.get("kind") == "END":
                add_ref(result, "$steps.resendEach.result.itemFailures")
    root["onFailure"] = [{
        "when": {
            "predicate": "ActualSourceFailureEscapesControllerMethod",
            "args": [], "evidence": [deepcopy(doc["source"])],
        },
        "handling": "PROPAGATE", "handlerEvidence": [],
        "result": {
            "http": {"status": "UNKNOWN", "bodyPresent": "UNKNOWN"},
            "business": {"status": "UNKNOWN", "code": "REQUEST_ABORTED",
                         "meaning": "Source failure escapes; retain actual failures and effects"},
            "background": {"status": "NOT_APPLICABLE", "continuationRefs": []},
            "failures": [], "failureCollections": [{"ref": root_ref}],
            "effectDisposition": deepcopy(root_escape_effect_disposition),
        },
        "control": {"kind": "PROPAGATE_FAILURE"},
    }]
    doc["flow"] = security + [root]
    doc["dslVersion"] = "0.2.3"
    # Review/progress/source identity/wire unknowns are unchanged. No PASSED.
    return doc

# Complete aggregation wiring for both actual definitions:
# single_out = expand_failure_aggregation(single_source_repaired_doc,
#     single_reviewed_origin_ids, single_reviewed_escape_effect_disposition)
# bulk_out = expand_failure_aggregation(bulk_source_repaired_doc,
#     bulk_reviewed_origin_ids, bulk_reviewed_escape_effect_disposition)
# Static prerequisite/acceptance assertions, before saving either output:
# validate_023(single_out); validate_023(bulk_out)
# verify_origin_inventory_against_source_and_effect_coverage(...)
# verify_source_baseline_and_nine_dimensions(...)
```

函数刻意不伪造 source原槽、effectDisposition 或外审结果：聚合展开在已源修文档及已核对的 E/根逃逸效果处置输入上是完整确定的；缺原槽/效果边界直接拒绝生成而非补空。输入列表分别属于各根；根逃逸 effectDisposition 必须按已有规则覆盖真实先前/current/未执行效果，已确认远端保留与事务未知分别填入，不能把所有实例写成同一个 UNKNOWN。最后三个验收动作由正式检查器执行，不是 DSL 的新增字段。deepcopy 保留现有 aliases，静态遍历避免重复展开；steps_in 仅用于这两条已源修的内嵌 ACTION/TRANSACTION/LOOP/DECISION 子树，不宣称它是覆盖任意 CALL/resultHandling 的通用 DSL 校验器。结果引用必须依据真实loop支配复核，不能盲目给循环之前的END加itemFailures。Forvalter源方法只有循环之后正常END；全局security末端被保持在root外。

## 静态检查与 negative mutants

实现应以 `yaml.CSafeLoader` 全量加载、按容器 identity 去重进行源码/定义投影；不能只检索文本或重复展开巨大 END 表。检查器至少输出如下确定错误，且不得把「提案示例能解析 YAML」当源语义已通过。

| 检查 | 必须验证 | 必须拒绝的 mutant |
|---|---|---|
| version feature gate | 新字段仅0.2.3；旧文档不重解释 | 在0.2.2挂 failureCollections 或把 effect quantification 直接挂 failures |
| catch-local binding | SOURCE_CATCH第一READ、参数真实、类型和 evidence、正常捕获路径支配 | `$failure.e`、PROPAGATE中sourceLocal、readException先读message、引用别的catch/迭代的e |
| catch scope | service+addSuccess在Controller try；handler非该try的一部分 | catch仅包事务、把warn/addFailure放回同一catch保护范围、把finalResponse放进catch |
| result availability | 只有declared FailureCollection前缀可早读 | 失败populate.result.benefit、失败controllerTry.result.inputTreatment、未执行validator正常DTO |
| event emitters | sources精确解析至已声明源失败槽，覆盖E | collect写「ALL_FAILURES」、遗漏checkPrevious/validationWarn/addFailure/finalResponse、引用普通business result作为source |
| occurrence identity | 同一传播沿用identity；新throw/handler fail有新ordinal | 每经过一个catch都新event、仅按Throwable/message/ID去重、把内validator原失败替换成checked guard失败 |
| prefix correctness | 进入时空、当前新失败先登记、abort含current、未开始项不入集 | 只collect COMPLETED_ITERATIONS、失败后collection消失、warn失败前原异常未登记、为zeroitem制造占位异常 |
| duplicate-input preservation | 两个输入index产生独立事件，即使PairSet重复 | 把输入转Set、把failure list转Set<Pair>、以treatmentId选择迭代 |
| aggregation | final/propagate信封显式来源，归一化后每个真实event恰好一次 | 最终failures[]无collectionRefs、root+loop引用使同event出现两次、发生冲突后静默覆盖 |
| Error/handler escape | Exception catches排除Error；handler新异常传播 | Error作为Controller成功fallback、warning失败后仍NEXT、abort后继续未执行项 |
| transaction/effect independence | newtx exit先于addSuccess；prior独立效果保留 | 后项失败回滚所有前项、harFeil证明remote未发、source set空就删effects |
| semantic path coverage | 基于源结构覆盖所有reachable exit/branch | 只验证happy END；opaque source参数/transform未绑定却写完成 |

上表从上至下分别使用确定错误码 `F023_VERSION_GATE`、`F023_CATCH_LOCAL`、`F023_CATCH_SCOPE`、`F023_RESULT_UNAVAILABLE`、`F023_ORIGIN_COVERAGE`、`F023_OCCURRENCE_IDENTITY`、`F023_PREFIX_LOSS`、`F023_DUPLICATE_INPUT_LOSS`、`F023_AGGREGATION_COVERAGE`、`F023_EXCEPTION_ESCAPE`、`F023_EFFECT_BOUNDARY`、`F023_PATH_COVERAGE`。诊断最少携带definitionId、stepId、结果/引用字段路径和证据行；静态路径携带loopId与可达条件，具体离线trace额外携带实际输入index。尚无真实迭代时不得伪造index。YAML解析错误与这些语义错误分别报告。

必须有固定期望轨迹的离线解释器/静态 trace fixtures，不能触发业务服务：

1. 零项：两个Set空，event序列空。
2. 单项先发生 validator `checkPrevious` 原异常，catch正常返回；guard227新checked异常被Controller记录：恰有两个 occurrence，顺序原异常→guard，无第三条「Controller caught」event。
3. 单项原异常→validator warn新异常→Controller catch正常：保留两条；若Controller warn又失败，则三条，根逃逸且无finalResponse。
4. 重复ID两项分别原失败且相同message：HTTP PairSet可为一条，FailureCollection仍两条，iterations分别0/1。
5. 第0项独立事务成功，第1项未捕获Error：保留第0项effects，第1项current Error event，后项零贡献，正常END不执行。
6. 第0项成功、第1项service Exception被捕获、addFailure自身失败：第1项原事件及handler新事件齐全，后项跳过。
7. 所有项已结束但finalResponse失败：root prefix追加wrapper event，source item sets不改；已确认事务/remote effects仍在。
8. 同一个transport Exception经过common handleException映射/重抛及Controller catch：一个原失败 occurrence，mapping链有证据，不添加「integration wrapper」event。handleException自身另抛异常则是新event。
9. root+loop两collection都观察同event：归一化一次；同ordinal/identity但内容不同：检查失败。
10. owner未进入：exists false；owner已进入但第一个body步骤失败：前缀有current event，但不存在body普通返回结果。

每个mutant须独立改变一条规则，并断言具体error code、源step与输入index，而不是「总输出与实现一致」。将上述fixtures迁移到两条定义后复核所有计算结果消费者/branch支配，不能用一次collection检查替代九维源审。

## 兼容与实施顺序

这是三个可选语法位置加一个failure-item可选身份字段的 additive 修订：`sourceLocal` 值形式、ACTION/LOOP typed collect、`result.failureCollections`、`failure.occurrence`。0.2.0/0.2.1/0.2.2 原含义有效；不迁移的文档不获得隐式prefix/ledger行为，也不能因新规则被自动标为正确。0.2.1 catch scope与0.2.2 effect quantification原规则继续有效。

parent 可按已授权步骤2决定实施，无需本辅助任务请求用户确认：

1. 按契约323–329记录0.2.3理由、字段语义、旧版本兼容、两条受影响定义及检查器迁移范围；不批量升级其余定义。
2. 先实现本节规则的静态检查/离线轨迹及negative mutants，再按公共源表机械展开两条定义的failure slots/collectors，保留正式详细源码子树和source基线。
3. 修正真实catch/参数/计算支配，应用两条完整聚合迁移结构，复检同Throwable链、重复ID、current Error/handlerfail、wrapperfail和全部九维。
4. 分别记录修复/内部验证与剩余SDK/runtime UNKNOWN；不能授予external PASSED，也不代表全部209定义或任何后续阶段完成。

本文件的source-line引用是静态证据。标准控制流规则用于规范定义；没有声明线上SDK版本、logger必定抛错、实际proxy提交结果或任何锁/幂等保证。

本辅助任务已验证8个YAML代码块可由CSafeLoader解析、1个Python迁移函数代码块可由ast.parse解析、本地证据链接及行号存在；两个当前完整GT文档已分别用CSafeLoader加载并按容器身份去重投影。未执行迁移函数、未生成正式定义、未实现或运行尚不存在的0.2.3语义检查器/trace fixtures。这些检查只支持提案可阅读与语法可解析，不构成两定义或全部209定义的语义完成标签。
