# BisysController Endpoint Source Facts

## POST /api/bisys/hent-utvidet-barnetrygd

### 1. 基本信息

- Operation ID：`op.http.bisys-controller.hent-utvidet-barnetrygd`
- Handler：[BisysController.hentUtvidetBarnetrygd](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/bisys/BisysController.kt:65)
- 类型：`CROSS_SERVICE`（远程与本地只读聚合）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

为给定 personident 汇总 Infotrygd 与本地 BA-SAK 中从指定日期起的扩展儿童补贴和小儿附加补贴期间；按补贴类型、金额、人工计算标志和共同居住标志合并连续/重叠期间，并排序返回。

### 3. 输入与前置检查

- 请求体：`personIdent`、`fraDato`；类级 Azure AD 认证，无额外角色校验。
- 若 `fraDato` 早于“服务器当前日期减 5 年”，立即抛 `EksternTjenesteFeilException`，HTTP 状态显式为 BAD_REQUEST；恰好边界日允许。
- 源码未对 ident 空值/格式做 Controller 校验；后续 Aktør/PDL 解析负责失败。

### 4. 公共执行链

`Controller → PersonidentService.hentAktør → PDL ident 查询（按需）→ 获取 Aktør 全部历史 fødselsnummer → 对每个 ident 调 Infotrygd → 查本地 fagsak/最后已执行 behandling/TilkjentYtelse → 合并期间 → 返回`。

### 5. 分支

#### B1：日期超出五年

- 不调用 Service；无读取/写入；抛 BAD_REQUEST 包装异常，message 为 `fraDato kan ikke være lenger enn 5 år tilbake i tid`。

#### B2：请求 ident 无法在 PDL 找到

- Service 抛 `Feil` 且 `httpStatus == NOT_FOUND` 时，Controller 转换为 BAD_REQUEST `EksternTjenesteFeilException`，对外消息 `Fant ikke personIdent i PDL`。
- 其他 `Feil` 不进入该特例。

#### B3：Infotrygd 查询循环

- 先通过 PDL `hentIdenter(historikk=true)` 取得 Aktør 的全部 `FOLKEREGISTERIDENT`。
- 对每个 ident 顺序 POST `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/utvidet`，body `{personIdent, fraDato: YearMonth}`。Client 对任意 Exception 最多重试 3 次、间隔配置默认 5 秒；最终失败包装为 RuntimeException。
- zero ident：不调用 Infotrygd，继续本地读取；多个 ident 时任一中途失败使请求失败，之前成功的远程读取不会产生部分响应。
- 证据：[BisysService.kt:55](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/ekstern/bisys/BisysService.kt:55)、[InfotrygdBarnetrygdClient.kt:99](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt:99)。

#### B4：无本地 fagsak、无已执行 behandling 或无支付命令

- `finnFagsakForAktør` 为空，或找不到最后已执行 behandling：本地期间为空。
- 有 behandling 但 `findByBehandlingAndHasUtbetalingsoppdrag` 为空：本地期间也为空。
- 仍返回 Infotrygd 期间（如有），不视为 NOT_FOUND。

#### B5：存在本地支付期间

- 只保留申请人份额 `erSøkersAndel()`，且 `stønadTom >= fraDato所在月`。
- `erUtvidet()` 映射为 `UTVIDET`，否则映射为 `SMÅBARNSTILLEGG`；金额取计算支付额，`manueltBeregnet=false`，共同居住来自份额。
- 不裁剪早于 fraDato 开始但结束在范围内的期间。

#### B6：期间合并

- 先分别按补贴类型过滤，再按金额分组；组内按 `fomMåned` 排序。
- 若上一结果的 `tomMåned` 为 null，或不早于下一期间开始月的前一月，并且 `manueltBeregnet`、`deltBosted` 相同，则合并并把结束月替换为下一期间的结束月；否则保留新期间。
- 因 null 结束月也进入合并，后续期间可能把原本 null 的结束月改为非 null；这是源码实际 fold 结果。
- 最终按 `stønadstype`、`fomMåned` 排序。

#### B7：其他运行时异常

- Controller 捕获 RuntimeException 并统一包装为默认状态的 `EksternTjenesteFeilException`；message 使用原异常 message，null 时使用固定未知错误文本。
- 非 RuntimeException 不被该 catch 捕获。

### 6. 状态与数据影响汇总

- 本地持久化：无。
- 本地读取：Personident/Aktør、Fagsak、最后已执行 Behandling、含支付命令的 TilkjentYtelse 及份额。
- 外部读取：PDL identer、每个历史 ident 的 Infotrygd 期间。
- 内存处理：汇总、过滤、分组、连续期间合并与排序。

### 7. 跨服务与异步关系

- PDL GraphQL `hentIdenter` 用于 ident/Aktør 解析和历史 fødselsnummer。
- Infotrygd `POST /infotrygd/barnetrygd/utvidet`；响应 periods 直接参与与本地数据合并。
- 无 Task/Event。

### 8. 失败与部分成功

- 所有操作只读；无本地回滚问题。
- 多 ident 调用中前序远程读取成功、后序失败时，HTTP 整体失败且不返回部分 periods。
- Infotrygd 与本地读取无共同快照，跨系统时点一致性和去重合同未证明；合并仅依赖期间属性，不追踪数据来源。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把 PDL ident 展开、Infotrygd 多次查询和本地期间合并视为同一人工边界。
- 需人工关注 null 结束月在后续合并时可能被覆盖的源码语义。

### 10. 证据范围与置信度

- 已追踪到输入 guard、PDL/Infotrygd transport、本地 Repository、循环和合并算法、异常映射。
- 未进入外部服务数据一致性与 Spring Retry 代理运行合同。
- 置信度：`HIGH`。

### 11. 对象状态事实

```yaml
objectStateFacts: []
observations:
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: validated request business key
    binding: Aktør.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/bisys/BisysController.kt
    lines: 70-90
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt
    lines: 76-96
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/bisys/BisysController.kt
    lines: 65-85
    fact: 原事实卡已定位的直接源码证据
  - path: src/main/kotlin/no/nav/familie/ba/sak/ekstern/bisys/BisysService.kt
    lines: 55-75
    fact: 原事实卡已定位的直接源码证据
  - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt
    lines: 99-119
    fact: 原事实卡已定位的直接源码证据
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request business key
    binding: Personident.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: validated request business key
    binding: Fagsak.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: validated request business key
    binding: Behandling.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: TilkjentYtelse
  instanceRole: observedTilkjentYtelse
  identity:
    input: validated request business key
    binding: TilkjentYtelse.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
- objectType: InfotrygdStønad
  instanceRole: observedInfotrygdStnad
  identity:
    input: validated request business key
    binding: InfotrygdStønad.id or association key
  reason: 当前 Endpoint 只读取、校验或构造响应；没有同步提交该对象的本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 本地持久化：无。 - 本地读取：Personident/Aktør、Fagsak、最后已执行 Behandling、含支付命令的 TilkjentYtelse 及份额。 - 外部读取：PDL identer、每个历史 ident 的 Infotrygd 期间。 - 内存处理：汇总、过滤、分组、连续期间合并与排序。'
  evidence: *id001
transactionFacts:
  boundary: READ_ONLY_OR_EXTERNAL_BOUNDARY
  committedBeforeHttpSuccess: false
  rollbackOnLocalFailure: false
  partialSuccessPossible: false
  detail: '- 所有操作只读；无本地回滚问题。 - 多 ident 调用中前序远程读取成功、后序失败时，HTTP 整体失败且不返回部分 periods。 - Infotrygd 与本地读取无共同快照，跨系统时点一致性和去重合同未证明；合并仅依赖期间属性，不追踪数据来源。 - 是否把 PDL ident 展开、Infotrygd 多次查询和本地期间合并视为同一人工边界。 - 需人工关注 null 结束月在后续合并时可能被覆盖的源码语义。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- PDL GraphQL `hentIdenter` 用于 ident/Aktør 解析和历史 fødselsnummer。 - Infotrygd `POST /infotrygd/barnetrygd/utvidet`；响应 periods 直接参与与本地数据合并。 - 无 Task/Event。'
  endpointCommittedEffectsOnly: false
unresolvedPreStates: []
```
