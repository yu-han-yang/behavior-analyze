# BehandlingController Endpoint Source Facts

源码入口：`src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt`

本文件描述该 Controller 的四个 HTTP Endpoint。它不定义或合并 Business Behavior。

---

## POST /api/behandlinger

### 1. 基本信息

- Operation ID：`op.http.behandling-controller.opprett-behandling`
- Handler：`BehandlingController.opprettBehandling`
- 源码入口：`src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:49`
- 类型：`MIXED`（本地状态、持久化 Task、外部读取和后续异步处理）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

为指定 fagsak 创建新的 behandling，或者在满足条件时复用并重置已有的活动 behandling。新建路径还会初始化 Vedtak、人员基础、规则评估和 EØS 相关基础，可能停用旧实例、保存申请信息、创建 Gosys Oppgave Task，并在首次处理时创建向 Infotrygd 发送“开始处理”消息的 Task。

该 Endpoint 的数据库处理完成后，还会重新检查当前操作者是否仍能访问新 behandling，并组装完整响应；因此存在“本地处理可能已完成，但 HTTP 响应阶段失败”的路径。

### 3. 输入与前置检查

输入 `NyBehandling` 包含：fagsakId、申请人 ident、处理类型、处理原因、类别/子类别、是否自动处理、儿童 ident、迁移日期、申请接收日期及申请信息。

请求对象构造时执行三项校验：

1. `søkersIdent` 为空：抛出 `Feil`，不进入 Controller 方法。
2. 类型为 `MIGRERING_FRA_INFOTRYGD`、原因是人工迁移且没有新迁移日期：抛出 `FunksjonellFeil`。
3. 类型为首次处理或重新评估、原因是申请且没有申请接收日期：抛出 `FunksjonellFeil`。

证据：`BehandlingController.kt:146-174`。

进入方法后：

- 校验操作者对申请人有 CREATE 权限。
- 要求至少具有 `SAKSBEHANDLER` 角色。
- 任一权限检查失败时，不创建 behandling。

证据：`BehandlingController.kt:51-59`。

### 4. 公共执行链

```text
BehandlingController.opprettBehandling
→ TilgangService：申请人权限和角色校验
→ StegService.håndterNyBehandlingOgSendInfotrygdFeed
  → 原因相关校验
  → BehandlingService.opprettBehandling：创建、复用或拒绝
  → 选择儿童 ident
→ StegService.håndterPersongrunnlag
    → RegistrerPersongrunnlag
      → 费率调整时复制人员基础；其他处理重新读取人员资料并创建人员基础
      → 按处理原因创建、复制或暂不创建规则评估
      → 存在上一已决定处理时复制 Kompetanse、UtenlandskPeriodebeløp、Valutakurs
    → 通用步骤权限/状态校验和下一步骤持久化
  → 首次处理时创建 Infotrygd feed Task
→ Controller 再次校验对新 behandling 的访问权限
→ UtvidetBehandlingService 读取并组装响应
```

主要证据：

- `BehandlingController.kt:50-69`
- `StegService.kt:72-123`
- `BehandlingService.kt:66-142`
- `RegistrerPersongrunnlag.kt:21-55`
- [PersonopplysningGrunnlagForNyBehandlingService.kt:20](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/grunnlagForNyBehandling/PersonopplysningGrunnlagForNyBehandlingService.kt:20)
- [VilkårsvurderingForNyBehandlingService.kt:35](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/grunnlagForNyBehandling/VilkårsvurderingForNyBehandlingService.kt:35)
- [EøsSkjemaerForNyBehandlingService.kt:16](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/grunnlagForNyBehandling/EøsSkjemaerForNyBehandlingService.kt:16)

### 5. 决策分支

#### B1：原因是 HELMANUELL_MIGRERING

- 条件：`behandlingÅrsak == HELMANUELL_MIGRERING`。
- 读取：最后一个已决定的 behandling。
- 分支：若该 behandling 仍有持续支付，抛出 `FunksjonellFeil`；否则继续。
- 本地影响：拒绝分支没有新建 behandling。
- 证据：`StegService.kt:77-81,140-153`。

#### B2：原因是 ENDRE_MIGRERINGSDATO

- 条件：`behandlingÅrsak == ENDRE_MIGRERINGSDATO`。
- 读取：该 fagsak 是否已更新到最新费率。
- 分支：未更新时抛出 `FunksjonellFeil`；已更新时继续。
- 证据：`StegService.kt:78-80,132-138`。

#### B3：fagsak 不存在

- 条件：`fagsakRepository.finnFagsak(fagsakId) == null`。
- 结果：抛出 `FunksjonellFeil`。
- 本地影响：没有创建 behandling。
- 证据：`BehandlingService.kt:67-71`。

#### B4：没有活动 behandling，或者读取到的活动 behandling 已 AVSLUTTET

- 条件：`aktivBehandling == null || aktivBehandling.status == AVSLUTTET`。
- 作用：进入新建流程，而不是复用流程。
- 读取：上一个已决定 behandling、当前/历史类别和子类别、规则评估和历史支付份额。
- 计算：根据请求覆盖值和历史值确定 kategori、underkategori。
- 创建：新的 `Behandling`，并初始化处理步骤。
- 校验：验证请求的处理类型是否允许基于上一个已决定 behandling 创建。
- 证据：`BehandlingService.kt:73-103`。

新建流程内部还有以下独立条件：

##### B4.1：保存前二次查询发现活动 behandling

- 条件：`lagreNyOgDeaktiverGammelBehandling` 再次查询到活动实例。
- 本地持久化影响：旧实例 `aktiv: true → false` 并 flush；发布旧实例的统计事件；随后保存新实例。
- 说明：该二次读取可能与前一次读取结果不同，不能和“没有旧实例”合并。
- 证据：`BehandlingService.kt:187-204`。

##### B4.2：二次查询没有活动实例，但 Infotrygd 有冲突

- 条件：没有活动本地 behandling，同时 Infotrygd 存在开放案件，或者当前不是迁移且 Infotrygd 有持续案件。
- 外部读取：以申请人全部本地 personident 为 `søkersIdenter`、空 `barnasIdenter`，先 POST `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/aapen-sak`；仅当该结果为 false 且当前 behandling 不是迁移时，才 POST `${FAMILIE_BA_INFOTRYGD_API_URL}/infotrygd/barnetrygd/lopende-barnetrygd`。任一调用异常会记录后原样抛出。
- 结果：抛出 `FunksjonellFeil`，不保存新 behandling。
- 证据：[BehandlingService.kt:192](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:192)、[InfotrygdBarnetrygdClient.kt:35](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt:35)。

##### B4.3：保存新的 behandling

- 本地持久化影响：`newBehandling: 不存在 → 持久化`。
- 后续：创建或更新 `ArbeidsfordelingPåBehandling`。非费率调整路径根据申请人及儿童中最严格的地址保护等级选 ident，POST `${FAMILIE_INTEGRASJONER_API_URL}/arbeidsfordeling/enhet/BAR`；响应必须恰好一项。若新人员基础引入了更严格地址，人员基础保存后会再次确定处理单位。首次数据库版本时另记录指标。
- 处理单位发生变化且已有旧单位时，会写处理日志，并对该 behandling 的未完成 Oppgave 调用外部 Oppgave 更新；具体分支由 `OppgaveService.endreTilordnetEnhetPåOppgaverForBehandling` 决定。
- 可选申请信息：`søknadMottattDato != null` 时保存申请信息。
- 发布新 behandling 的统计事件。
- 证据：[BehandlingService.kt:104](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:104)、[ArbeidsfordelingService.kt:65](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/arbeidsfordeling/ArbeidsfordelingService.kt:65)、[IntegrasjonClient.kt:96](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt:96)。

##### B4.4：初始化 Vedtak

- 本地持久化影响：`newVedtak: 不存在 → 持久化`。
- 若该 behandling 已有 active Vedtak，则先将旧 Vedtak `aktiv: true → false`；对于正常新建路径通常不存在旧 Vedtak，但源码保留该分支。
- 自动处理时，新 Vedtak 会立即设置 `vedtaksdato`；手工处理时为 null。
- 证据：`BehandlingService.kt:145-174`。

##### B4.5：是否创建 BehandleSak Oppgave Task

- 条件：`lagretBehandling.opprettBehandleSakOppgave()`。
- true：创建并保存 `OpprettOppgaveTask`，payload 关联 behandlingId，可能包含指定处理人。
- false：不创建该 Task。
- 本地持久化影响：true 分支中 `PersistentTask: 不存在 → 持久化`。
- 事务说明：注释明确要求 behandling 创建失败时 Task 一并回滚；具体提交点仍依赖 Spring 事务代理。
- 证据：`BehandlingService.kt:119-134`。

#### B5：存在活动 behandling，且步骤早于 BESLUTTE_VEDTAK

- 条件：新建条件为 false，且 `aktivBehandling.steg < BESLUTTE_VEDTAK`。
- 作用：复用已有实例。
- 本地持久化影响：为已有实例增加 `FØRSTE_STEG` 步骤状态，将 status 设置为 `initStatus()`，然后保存。
- 前态说明：前态不是 `AVSLUTTET`；进入该分支已经排除了 AVSLUTTET。具体旧 status 应从读取值表达，不能固定写成某一个枚举。
- 证据：`BehandlingService.kt:136-140`。

#### B6：存在活动 behandling，且已经到达或超过 BESLUTTE_VEDTAK

- 条件：新建条件为 false，且复用条件为 false。
- 结果：抛出 `FunksjonellFeil`，提示已有未完成处理。
- 本地影响：不创建、不复用。
- 证据：`BehandlingService.kt:141-145`。

#### B7：儿童 ident 来源

- 原因是 `FØDSELSHENDELSE` 或 `HELMANUELL_MIGRERING`：直接使用请求中的 `barnasIdenter`。
- 其他原因且类型是首次处理：使用空列表。
- 其他原因且类型为重新评估、技术变更或 Infotrygd 迁移：从上一个已结束 behandling 的支付数据推导儿童。
- Infotrygd 迁移但原因不是 `ENDRE_MIGRERINGSDATO`：抛出 `Feil`。
- 读取历史儿童时会调用人员信息服务；单个儿童出现 `PdlPersonKanIkkeBehandlesIFagsystem` 时，该儿童被忽略，其余儿童继续。
- 未知处理类型/原因组合：抛出 `Feil`。
- 证据：`StegService.kt:86-123,126-130,156-171`。

#### B8：登记人员基础前的通用步骤校验

- `håndterSteg` 再次校验对新/复用 behandling 的 UPDATE 权限、执行 `REGISTRERE_PERSONGRUNNLAG` 所需最低角色、处理未处于 `SATT_PÅ_VENT`、未到 `SISTE_STEG`，并检查当前步骤与目标步骤的顺序和 `BESLUTTE_VEDTAK` 锁定规则。
- 任一校验或 pre/post 校验失败，异常被记录指标后原样抛出；外层 `@Transactional` 方法的本地写入回滚语义取决于 Spring 异常类型与代理合同。
- 成功时根据 behandling 计算下一步骤，校验其与 status 的组合，并通过 `leggTilStegPåBehandlingOgSettTidligereStegSomUtført` 保存步骤状态。
- 证据：[StegService.kt:436](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt:436)。

#### B9：人员基础——费率调整与普通处理

##### B9.1：费率调整

- 条件：`behandling.erSatsendring()`。
- 若不存在上一已决定 behandling，抛出 `Feil`。
- 读取/外部调用：解析申请人 Aktør；若本地 Personident/AktørId 均未命中，则 POST PDL `/graphql` 执行 `hentIdenter` 查询。读取上一 behandling 的活动人员基础，并按上一处理的已支付儿童筛选后复制到当前 behandling。
- 本地持久化影响：ident 不存在时可能创建 Aktør/Personident；当前 behandling 如已有活动人员基础则先置 `aktiv: true → false` 并 flush；随后保存复制出的新活动 `PersonopplysningGrunnlag` 及其人员子实体。
- 证据：[PersonopplysningGrunnlagForNyBehandlingService.kt:26](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/grunnlagForNyBehandling/PersonopplysningGrunnlagForNyBehandlingService.kt:26)、[PersonidentService.kt:87](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/personident/PersonidentService.kt:87)、[PersongrunnlagService.kt:324](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt:324)。

##### B9.2：非费率调整

- 输入来源：申请人 ident、B7 得到的儿童 ident，以及按 `skalTaMedBarnFraForrigeBehandling` 决定是否加入的上一处理已支付儿童；有上一处理时沿用其申请人 målform，否则使用 `NB`。
- ident 解析：每个 ident 先查本地 Personident 和 AktørId；均未命中时调用 PDL GraphQL `/graphql` 的 `hentIdenter`。若 PDL 映射到既有 Aktør 但出现新活动 fødselsnummer，会停用其旧活动 Personident 并保存新 Personident；完全不存在时创建 Aktør 与 Personident。
- 人员资料外部读取：迁移/费率调整只调用 PDL 简单人员查询；其他处理调用包含关系和登记信息的 PDL 查询。关系人的地址保护检查还会调用 familie-integrasjoner 权限服务；无访问权的关系被掩码，`PdlPersonKanIkkeBehandlesIFagsystem` 的单个关系被忽略。
- 本地持久化影响：先停用当前 behandling 的旧活动人员基础（若有），再创建新 `PersonopplysningGrunnlag`；为申请人、当前/历史儿童创建 `Person` 及住所、地址、婚姻、国籍/成员资格、死亡和可选劳动关系子实体。自动处理且申请人最强成员资格为 EØS 时，若当前儿童的父亲/共同母亲集合恰好只有一个，还加入 `ANNENPART`；集合为空或多于一个时不加入。
- 自动处理的 EØS 申请人及选中的另一方会 POST familie-integrasjoner `/aareg/arbeidsforhold`，查询最近五年的劳动关系；远端结果写入人员基础的 `GrArbeidsforhold` 子实体。
- 保存人员基础后再次确定处理单位并发布 fagsak 统计事件。
- 证据：[PersongrunnlagService.kt:201](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt:201)、[PdlIdentRestClient.kt:32](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PdlIdentRestClient.kt:32)、[PersonopplysningerService.kt:28](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PersonopplysningerService.kt:28)、[IntegrasjonClient.kt:131](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt:131)。

#### B10：规则评估按处理原因分派

- `ENDRE_MIGRERINGSDATO`：要求上一已决定 behandling 和新迁移日期；从当前人员基础和上一规则评估生成新规则评估并保存。之后读取既有迁移日期；若新日期不早于既有日期则抛 `FunksjonellFeil`，否则保存新的 `BehandlingMigreringsinfo`。
- `HELMANUELL_MIGRERING`：要求新迁移日期；从当前人员基础生成迁移规则评估，并保存 `BehandlingMigreringsinfo`。
- `SATSENDRING`：要求上一已决定 behandling；复制其活动规则评估并复制全部 `EndretUtbetalingAndel` 到当前 behandling。
- 其他非 `SØKNAD`、非 `FØDSELSHENDELSE` 原因：生成初始规则评估。若当前 behandling 尚无规则评估且有上一已决定 behandling，则从上一规则评估合并并复制 EndretUtbetalingAndel；若当前已有活动规则评估，则生成新版本并停用旧版本；两者均不存在时直接保存初始规则评估。
- `SØKNAD` 或 `FØDSELSHENDELSE`：这里只记录日志，不创建规则评估。也就是说，本 Endpoint 的此阶段并非无条件“创建规则评估”。
- 所有保存新版本的路径：若当前 behandling 已有活动规则评估，先置 `aktiv: true → false` 并 flush，再保存新规则评估。
- 证据：[VilkårsvurderingForNyBehandlingService.kt:35](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/grunnlagForNyBehandling/VilkårsvurderingForNyBehandlingService.kt:35)、[VilkårsvurderingService.kt:40](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/vilkårsvurdering/VilkårsvurderingService.kt:40)、[BehandlingService.kt:273](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:273)。

#### B11：是否复制 EØS 表单

- 无上一已决定 behandling：不读取、不写入 EØS 表单。
- 有上一已决定 behandling：分别读取上一 behandling 的 Kompetanse、UtenlandskPeriodebeløp、Valutakurs；删除当前 behandling 已有同类记录，并将复制记录的 `behandlingId` 改为当前 id 后批量保存。
- `kopierOgErstattSkjemaer` 不调用 endringsabonnenter；因此本路径只认定 Repository 删除/保存，不推断额外订阅副作用。
- 证据：[EøsSkjemaerForNyBehandlingService.kt:16](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/grunnlagForNyBehandling/EøsSkjemaerForNyBehandlingService.kt:16)、[PeriodeOgBarnSkjemaService.kt:48](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/eøs/felles/PeriodeOgBarnSkjemaService.kt:48)。

#### B12：是否创建 Infotrygd 开始处理 Feed Task

- 条件：最终 behandling 类型为 `FØRSTEGANGSBEHANDLING`。
- true：`InfotrygdFeedService` 创建并保存 `SendStartBehandlingTilInfotrygdTask`；payload 为 `StartBehandlingDto(fnrStoenadsmottaker = 申请人活动 fødselsnummer)`，properties 包含 `personIdenter` 和可用时的 `callId`。
- false：不创建该 Task。
- 这不是当前 HTTP 请求中的直接远程发送，而是持久化异步 Task。
- 后续 Handler `SendStartBehandlingTilInfotrygdTask.doTask` 反序列化 payload，并 POST `${FAMILIE_BA_INFOTRYGD_FEED_API_URL}/barnetrygd/v1/feed/startbehandlingsmelding`。仅 `IOException` 最多重试三次；其他异常记录后抛出。Handler 结果不改变已返回的 HTTP response。
- 证据：[StegService.kt:72](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt:72)、[SendStartBehandlingTilInfotrygdTask.kt:22](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/task/SendStartBehandlingTilInfotrygdTask.kt:22)、[InfotrygdFeedClient.kt:46](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdFeedClient.kt:46)。

#### B13：事务处理返回后的失败

- `håndterNyBehandlingOgSendInfotrygdFeed` 返回后，Controller 再次校验对新 behandling 的访问权限，并读取大量数据组装 `RestUtvidetBehandling`。
- 响应组装读取 Behandlung、申请基础、人员基础、处理单位、Vedtak、规则评估、支付份额、双人复核、追回、三类 EØS 表单、变更支付、错误币种、EØS 退款、收件人、等待状态、迁移日期和其他派生数据；缺少处理单位会直接 `error`。
- 任一后处理失败时，HTTP 请求失败，但之前事务中的 behandling、Vedtak 和 Task 可能已经提交。
- 精确提交时点取决于 Spring proxy；事实卡不能直接断言所有本地效果一定已提交，因此事务可见性为 `UNKNOWN_AFTER_TRANSACTION_RETURN`。
- 证据：[BehandlingController.kt:60](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:60)、[UtvidetBehandlingService.kt:68](/Users/yangyuhan/behavior-analyze/familie-ba-sak/src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/UtvidetBehandlingService.kt:68)。

### 6. 状态与数据影响汇总

- 新建路径：创建 Behandling、Vedtak、处理单位；可能保存申请信息、处理日志、Aktør/Personident 和多个 Task。
- 二次读取存在旧实例时：停用旧 Behandling。
- 复用路径：修改已有 Behandling 的步骤和 status。
- 人员基础阶段：费率调整复制人员基础；其他处理基于 PDL/关系/劳动信息创建新人员基础及人员子实体，并可能停用旧活动基础。
- 规则评估阶段：按原因创建、复制、替换或不创建规则评估；迁移路径另保存迁移日期，部分路径复制 EndretUtbetalingAndel。
- 有上一已决定 behandling 时，用其 Kompetanse、UtenlandskPeriodebeløp、Valutakurs 替换当前记录；否则不写 EØS 表单。
- 统计 publisher 和日志写入属于本地/事件副作用，但不等同于核心 Aggregate 状态。
- PDL、Infotrygd、处理单位等外部读取不会自动形成当前服务中的持久状态。

### 7. 跨服务与异步关系

- PDL：ident 解析使用 GraphQL `hentIdenter`；人员基础读取简单或“关系和登记信息”查询。部分关系/历史儿童的 `PdlPersonKanIkkeBehandlesIFagsystem` 按源码粒度忽略，主申请人及当前儿童的其他错误传播。
- familie-integrasjoner：读取关系人访问权限、处理单位（`POST /arbeidsfordeling/enhet/BAR`），自动 EØS 路径读取劳动关系（`POST /aareg/arbeidsforhold`）。处理单位变化时还可能经 OppgaveService 更新外部任务。
- Infotrygd：新建前依次/短路查询 `POST /infotrygd/barnetrygd/aapen-sak` 和非迁移时的 `POST /infotrygd/barnetrygd/lopende-barnetrygd`。
- `OpprettOppgaveTask`：后续创建 Gosys Oppgave。
- `SendStartBehandlingTilInfotrygdTask`：后续 POST `/barnetrygd/v1/feed/startbehandlingsmelding`。
- 统计事件：发布处理统计；是否异步及其持久化合同未在本卡展开。

### 8. 失败与部分成功

- 写入前失败：请求校验、权限、迁移 guard、fagsak 不存在、活动处理冲突、Infotrygd 冲突。
- 事务内失败：创建/保存 Behandling、Vedtak、人员基础、规则评估、EØS 复制或 Task 的异常向外传播。`håndterNyBehandlingOgSendInfotrygdFeed` 是外层 `@Transactional` 边界；具体异常是否触发回滚仍依赖 Spring/Jakarta 异常分类和代理合同。
- 远程成功、本地失败：PDL、arbeidsfordeling、aareg、Infotrygd 查询或 Oppgave patch 的远端效果/读取不能由本地事务回滚；其中查询通常无远端写效果，但 Oppgave patch 可能保留。
- 外部读取失败：PDL 的指定业务异常按儿童粒度忽略；其他异常通常传播。
- 事务后失败：访问复检或响应组装失败时，客户端可能看到失败，但处理数据可能已经完成。

### 9. 组装 Behavior 时需要人工决定的事项

- “新建 behandling”和“复用 behandling”是否属于一个 Behavior 的两个 Scenario，还是两个 Behavior。
- 人员基础、按原因生成的规则评估、迁移日期和 EØS 复制应当纳入主边界，还是作为子流程引用。
- 两类异步 Task 是否延伸当前 Behavior 边界。
- 事务后 HTTP 失败是否作为 `PARTIAL_FAILURE`。

### 10. 证据范围与置信度

- 已追踪：Controller、StegService、BehandlingService、RegistrerPersongrunnlag、三个人员基础子服务、Personident/PDL、Arbeidsfordeling、EØS Repository 复制、规则评估持久化、Task 创建与 Infotrygd Feed Handler、响应组装。
- 未进入外部实现：PDL、familie-integrasjoner、Infotrygd、Oppgave 和 Task 框架的服务端语义；其幂等、远端提交和框架重试合同未知。
- 置信度：`HIGH`（本仓库可见控制流与持久化）；外部系统最终效果为 `MEDIUM`。

---

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: newBehandling
    identity:
      input: generated id from repository save
      binding: Behandling.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Behandling.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt
        lines: 50-70
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 73-93
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt
        lines: 66-86
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt
        lines: 231-251
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt
        lines: 182-202
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/SendStartBehandlingTilInfotrygdTask.kt
        lines: 26-46
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt
        lines: 49-69
        fact: 原事实卡已定位的直接源码证据
    dataMutations: []
    observations: []
- objectType: Behandling
  instances:
  - instanceRole: previousActiveBehandling
    identity:
      input: validated request business key
      binding: Behandling.id or association key
    stateTransitions:
    - stateDimension: activeStatus
      sourceMapping:
        fields:
        - Behandling.aktiv
        interpretation: true/ACTIVE 表示活动，false/INACTIVE 表示保留历史但不再活动
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: ACTIVE
      to:
        kind: EXACT
        state: INACTIVE
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: Vedtak
  instances:
  - instanceRole: newVedtak
    identity:
      input: generated id from repository save
      binding: Vedtak.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Vedtak.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: PersonopplysningGrunnlag
  instances:
  - instanceRole: newPersonopplysningGrunnlag
    identity:
      input: generated id from repository save
      binding: PersonopplysningGrunnlag.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for PersonopplysningGrunnlag.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: Vilkårsvurdering
  instances:
  - instanceRole: newVilkårsvurdering
    identity:
      input: generated id from repository save
      binding: Vilkårsvurdering.id
    stateTransitions:
    - stateDimension: persistenceLifecycle
      sourceMapping:
        fields:
        - repository existence for Vilkårsvurdering.id
        interpretation: repository 保存、查询或删除证明持久化存在性
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: EXISTING
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: SYNCHRONOUS_LOCAL
      evidence: *id001
    dataMutations: []
    observations: []
- objectType: Task
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: Task.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - Task.id
        - Task.type
        - Task.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: *id001
    dataMutations: []
    observations: []
observations:
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: validated request and repository association
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Arbeidsfordeling
  instanceRole: observedArbeidsfordeling
  identity:
    input: validated request and repository association
    binding: Arbeidsfordeling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Oppgave
  instanceRole: observedOppgave
  identity:
    input: validated request and repository association
    binding: Oppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Aktør
  instanceRole: observedAktr
  identity:
    input: validated request and repository association
    binding: Aktør.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Personident
  instanceRole: observedPersonident
  identity:
    input: validated request and repository association
    binding: Personident.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Kompetanse
  instanceRole: observedKompetanse
  identity:
    input: validated request and repository association
    binding: Kompetanse.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: UtenlandskPeriodebeløp
  instanceRole: observedUtenlandskPeriodebelp
  identity:
    input: validated request and repository association
    binding: UtenlandskPeriodebeløp.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Valutakurs
  instanceRole: observedValutakurs
  identity:
    input: validated request and repository association
    binding: Valutakurs.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: EndretUtbetalingAndel
  instanceRole: observedEndretUtbetalingAndel
  identity:
    input: validated request and repository association
    binding: EndretUtbetalingAndel.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 新建路径：创建 Behandling、Vedtak、处理单位；可能保存申请信息、处理日志、Aktør/Personident 和多个 Task。 - 二次读取存在旧实例时：停用旧 Behandling。 - 复用路径：修改已有 Behandling 的步骤和 status。 - 人员基础阶段：费率调整复制人员基础；其他处理基于 PDL/关系/劳动信息创建新人员基础及人员子实体，并可能停用旧活动基础。 - 规则评估阶段：按原因创建、复制、替换或不创建规则评估；迁移路径另保存迁移日期，部分路径复制 EndretUtbetalingAndel。 - 有上一已决定 behandling 时，用其 Kompetanse、UtenlandskPeriodebeløp、Valutakurs 替换当前记录；否则不写 EØS 表单。 - 统计 publisher 和日志写入属于本地/事件副作用，但不等同于核心 Aggregate 状态。 - PDL、Infotrygd、处理单位等外部读取不会自动形成当前服务中的持久状态。'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '- 写入前失败：请求校验、权限、迁移 guard、fagsak 不存在、活动处理冲突、Infotrygd 冲突。 - 事务内失败：创建/保存 Behandling、Vedtak、人员基础、规则评估、EØS 复制或 Task 的异常向外传播。`håndterNyBehandlingOgSendInfotrygdFeed` 是外层 `@Transactional` 边界；具体异常是否触发回滚仍依赖 Spring/Jakarta 异常分类和代理合同。 - 远程成功、本地失败：PDL、arbeidsfordeling、aareg、Infotrygd 查询或 Oppgave patch 的远端效果/读取不能由本地事务回滚；其中查询通常无远端写效果，但 Oppgave patch 可能保留。 - 外部读取失败：PDL 的指定业务异常按儿童粒度忽略；其他异常通常传播。 - 事务后失败：访问复检或响应组装失败时，客户端可能看到失败，但处理数据可能已经完成。 - “新建 behandling”和“复用 behandling”是否属于一个 Behavior 的两个 Scenario，还是两个 Behavior。 - 人员基础、按原因生成的规则评估、迁移日期和 EØS 复制应当纳入主边界，还是作为子流程引用。 - 两类异步 Task 是否延伸当前 Behavior 边界。 - 事务后 HTTP 失败是否作为 `PARTIAL_FAILURE`。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- PDL：ident 解析使用 GraphQL `hentIdenter`；人员基础读取简单或“关系和登记信息”查询。部分关系/历史儿童的 `PdlPersonKanIkkeBehandlesIFagsystem` 按源码粒度忽略，主申请人及当前儿童的其他错误传播。 - familie-integrasjoner：读取关系人访问权限、处理单位（`POST /arbeidsfordeling/enhet/BAR`），自动 EØS 路径读取劳动关系（`POST /aareg/arbeidsforhold`）。处理单位变化时还可能经 OppgaveService 更新外部任务。 - Infotrygd：新建前依次/短路查询 `POST /infotrygd/barnetrygd/aapen-sak` 和非迁移时的 `POST /infotrygd/barnetrygd/lopende-barnetrygd`。 - `OpprettOppgaveTask`：后续创建 Gosys Oppgave。 - `SendStartBehandlingTilInfotrygdTask`：后续 POST `/barnetrygd/v1/feed/startbehandlingsmelding`。 - 统计事件：发布处理统计；是否异步及其持久化合同未在本卡展开。'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## PUT /api/behandlinger

### 1. 基本信息

- Operation ID：`op.http.behandling-controller.opprett-eller-oppdater-behandling-fra-hendelse`
- Handler：`BehandlingController.opprettEllerOppdaterBehandlingFraHendelse`
- 源码入口：`BehandlingController.kt:72`
- 类型：`ASYNC_TRIGGER`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

接收母亲和儿童 ident，将事件序列化为一个延迟执行的 `BehandleFødselshendelseTask` 并持久化。HTTP 请求本身不直接创建或更新 fagsak/behandling；实际业务处理由 Task Handler 稍后执行。

### 3. 输入与前置检查

- 请求体：`morsIdent`、`barnasIdenter`。
- 权限：要求 `SYSTEM` 角色。
- 权限失败发生在 try/catch 之外，直接终止，不创建 Task。
- 证据：`BehandlingController.kt:78-82`。

### 4. 公共执行链

```text
Controller
→ SYSTEM 权限校验
→ BehandleFødselshendelseTask.opprettTask
→ TaskRepositoryWrapper.save
→ success 或 illegalState response
```

### 5. 分支

#### B1：权限不足

- 结果：异常传播。
- 持久化影响：无 Task。

#### B2：当前时间位于夜间窗口

- Task trigger 基础时间调整到当天或次日 06:00，再额外延迟 7 天。
- payload：完整 `BehandleFødselshendelseTaskDTO`。
- properties：保存 `morsIdent`。
- 证据：`BehandleFødselshendelseTask.kt:108-120`。

#### B3：当前时间不位于夜间窗口

- Task trigger 使用当前时间，再额外延迟 7 天。
- 其他内容同 B2。

#### B4：Task 保存成功

- 本地持久化影响：`BehandleFødselshendelseTask: 不存在 → 持久化`。
- 返回：成功资源，文本为已创建 Task。
- 证据：`BehandlingController.kt:85-88`。

#### B5：Task 构造、序列化或保存抛出任意 Throwable

- Controller 捕获异常并返回 `illegalState` 资源。
- 最终是否存在 Task 取决于 Repository 调用失败发生在何处；通常 save 抛错表示未确认持久化，精确事务合同未展开。
- 证据：`BehandlingController.kt:84-91`。

### 6. 状态与数据影响汇总

- 当前请求唯一明确的业务持久化影响是创建 Task。
- 不直接创建 Fagsak、Behandling 或 Vedtak。

### 7. 跨服务与异步关系

后续 Handler：`BehandleFødselshendelseTask.doTask`。

Handler 的主要分支：

- 选择 BA：可能先创建费率调整并要求稍后重试；否则运行自动出生事件处理。
- 选择 Infotrygd：创建/发送 Infotrygd Feed 后续处理。
- 捕获 `FunksjonellFeil`：创建人工评估出生事件影响的 Oppgave Task。

这些是异步后续，不影响当前 HTTP 成功返回。证据：`BehandleFødselshendelseTask.kt:45-104`。

### 8. 失败与部分成功

- HTTP 成功只表示 Task 已保存，不表示出生事件已处理。
- 后续 Task 的失败、重试或人工降级不回写当前 HTTP 响应。

### 9. 组装 Behavior 时需要人工决定的事项

- Behavior 是否只覆盖“接收事件并排队”，还是延伸到 Task Handler 的 BA/Infotrygd/人工处理分支。

### 10. 证据范围与置信度

- 已追踪到 Task 创建和 Handler 的一级业务分支。
- Task 框架的 retry/commit 合同未展开。
- 置信度：`HIGH`（当前 HTTP 效果）；异步最终结果为 `MEDIUM`。

---

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: BehandleFødselshendelseTask
  instances:
  - instanceRole: createdTask
    identity:
      input: generated task id; payload/properties carry correlation
      binding: BehandleFødselshendelseTask.id and payload/properties
    stateTransitions:
    - stateDimension: executionLifecycle
      sourceMapping:
        fields:
        - BehandleFødselshendelseTask.id
        - BehandleFødselshendelseTask.type
        - BehandleFødselshendelseTask.triggerTid
        interpretation: Task 行及类型、payload/属性、触发时间证明已排队
      trigger:
        branch: 第 4 节对应的成功持久化分支
        step: 1
      from:
        kind: EXACT
        state: NON_EXISTENT
      to:
        kind: EXACT
        state: SCHEDULED
      guards:
      - 第 2、4 节列出的权限、存在性、可编辑性和业务校验
      outcome: SUCCESS
      transaction:
        boundary: LOCAL_TRANSACTION
        committedBeforeHttpSuccess: true
        rollbackOnLocalFailure: true
      asyncBoundary: TASK_SCHEDULED_ONLY
      evidence: &id001
      - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt
        lines: 73-93
        fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/BehandleFødselshendelseTask.kt
        lines: 104-124
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt
        lines: 17-37
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
      - path: src/main/kotlin/no/nav/familie/ba/sak/task/BehandleFødselshendelseTask.kt
        lines: 45-65
        fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
    dataMutations: []
    observations: []
observations:
- objectType: Behandling
  instanceRole: observedBehandling
  identity:
    input: validated request and repository association
    binding: Behandling.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Fagsak
  instanceRole: observedFagsak
  identity:
    input: validated request and repository association
    binding: Fagsak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Vedtak
  instanceRole: observedVedtak
  identity:
    input: validated request and repository association
    binding: Vedtak.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
- objectType: Task
  instanceRole: observedTask
  identity:
    input: generated task id; payload/properties carry correlation
    binding: Task.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- 当前请求唯一明确的业务持久化影响是创建 Task。 - 不直接创建 Fagsak、Behandling 或 Vedtak。'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: false
  detail: '- HTTP 成功只表示 Task 已保存，不表示出生事件已处理。 - 后续 Task 的失败、重试或人工降级不回写当前 HTTP 响应。 - Behavior 是否只覆盖“接收事件并排队”，还是延伸到 Task Handler 的 BA/Infotrygd/人工处理分支。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: 后续 Handler：`BehandleFødselshendelseTask.doTask`。 Handler 的主要分支： - 选择 BA：可能先创建费率调整并要求稍后重试；否则运行自动出生事件处理。 - 选择 Infotrygd：创建/发送 Infotrygd Feed 后续处理。 - 捕获 `FunksjonellFeil`：创建人工评估出生事件影响的 Oppgave Task。 这些是异步后续，不影响当前 HTTP 成功返回。证据：`BehandleFødselshendelseTask.kt:45-104`。
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## PUT /api/behandlinger/{behandlingId}/behandlingstema

### 1. 基本信息

- Operation ID：`op.http.behandling-controller.endre-behandlingstema`
- Handler：`BehandlingController.endreBehandlingstema`
- 源码入口：`BehandlingController.kt:91`
- 类型：`MIXED`（本地更新和远程 Oppgave 更新）
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

人工修改 behandling 的类别和子类别。如果值发生变化，保存本地 behandling，并同步修正尚未完成的外部 Oppgave；已在 Gosys 完成的任务则只在本地标记完成。没有变化时不写入主题，也不 patch 外部 Oppgave。

### 3. 输入与前置检查

- 路径：`behandlingId`。
- 请求：非空 `behandlingKategori`、`behandlingUnderkategori`。
- 校验：对 behandling 的 UPDATE 权限、至少 SAKSBEHANDLER 角色、behandling 可编辑。
- 任一校验失败时不读取或修改主题。
- 证据：`BehandlingController.kt:97-103`。

### 4. 公共执行链

```text
Controller 权限/可编辑校验
→ 读取 Behandling
→ BehandlingstemaService.oppdaterBehandlingstema
→ 可能保存 Behandling
→ 遍历未完成 DbOppgave，读取/patch 远程 Oppgave 或更新本地完成标志
→ 记录主题变更日志
→ 读取并组装 RestUtvidetBehandling
```

### 5. 分支

#### B1：behandling 为自动处理

- 条件：`behandling.skalBehandlesAutomatisk == true`。
- 结果：Service 直接返回原对象。
- 本地主题影响：无。
- 外部 Oppgave：不读取、不 patch。
- Controller 仍会组装并返回完整处理数据。
- 证据：`BehandlingstemaService.kt:38`。

#### B2：人工请求缺少类别或子类别

- Service 规则：`manueltOppdatert == true` 且任一覆盖值为空时抛出 `FunksjonellFeil`。
- 当前请求 DTO 两个字段均为非空类型，因此正常反序列化后的调用不会触发；无效 JSON 通常在进入方法前失败。
- 证据：`BehandlingstemaService.kt:39-41`。

#### B3：推导后的类别和子类别都未变化

- 条件：新 kategori 等于旧 kategori，且新 underkategori 等于旧 underkategori。
- 本地影响：不保存主题变化。
- 外部影响：不 patch Oppgave。
- 日志：不创建主题变更日志。
- 证据：`BehandlingstemaService.kt:55-62,96-98`。

#### B4：类别或子类别至少一个发生变化

- 内存赋值：更新 `behandling.kategori`、`behandling.underkategori`。
- 本地持久化：保存 behandling。
- 因 endpoint 传入 `manueltOppdatert=true`，保存后创建主题变更日志。
- 证据：`BehandlingstemaService.kt:63-95`。

对每个本地未完成 `DbOppgave`：

##### B4.1：远程 Oppgave 未完成，且主题或类型需要变化

- 外部读取：根据本地 `gsakId` 获取远程 Oppgave。
- 外部写入：PATCH 远程 Oppgave 的 `behandlingstema` 和/或 `behandlingstype`。
- 证据：`OppgaveService.kt:169-176`、`BehandlingstemaService.kt:70-86`。

##### B4.2：远程 Oppgave 未完成，但主题和类型已经一致

- lambda 返回 null，不执行 PATCH。
- 本地 DbOppgave 不变。

##### B4.3：远程 Oppgave 已完成

- 不 PATCH 远端。
- 本地持久化：`DbOppgave.erFerdigstilt: false/未知 → true`，随后 `saveAndFlush`。
- 证据：`OppgaveService.kt:176-181`。

### 6. 状态与数据影响汇总

- `Behandling.kategori`：旧值 → 请求/推导值，仅变化时保存。
- `Behandling.underkategori`：旧值 → 请求/推导值，仅变化时保存。
- `DbOppgave.erFerdigstilt`：远端已完成时置为 true。
- 远程 Oppgave：可能更新主题和类型。
- 本地主题变更日志：变化且为人工更新时创建。

### 7. 跨服务与异步关系

- 对每个未完成本地 Oppgave，读取 Gosys Oppgave。
- 需要变化时 PATCH Gosys Oppgave。
- 当前调用是同步外部调用，不创建异步 Task。

### 8. 失败与部分成功

- 本地 behandling 保存发生在远程 Oppgave 遍历之前。
- Service 有事务注解；远程调用失败时本地事务通常可能回滚，但此前已经成功 PATCH 的远程 Oppgave 无法随本地事务回滚。
- 多个 Oppgave 循环中间失败时，可能出现部分远程 Oppgave 已更新、后续未更新，而本地数据库最终回滚或未知的部分成功。
- Controller 在 Service 返回后还会组装响应；该阶段失败时本地/远程更新可能已经完成。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把每个 Oppgave 的循环失败位置作为独立 Scenario。
- 无变化分支是否作为 NO_OP Scenario。
- 远程部分更新、本地回滚是否作为 PARTIAL_FAILURE。

### 10. 证据范围与置信度

- 已追踪：Controller、BehandlingstemaService、OppgaveService 的遍历和 patch 决策。
- 未展开：IntegrasjonClient 的精确 HTTP endpoint、Spring/JTA 精确提交时点。
- 置信度：`HIGH`（分支与效果），事务最终可见性为 `MEDIUM`。

---

### 11. 对象状态事实

```yaml
objectStateFacts:
- objectType: Behandling
  instances:
  - instanceRole: targetBehandling
    identity:
      input: path.behandlingId
      binding: Behandling.id
    stateTransitions: []
    dataMutations:
    - field: Behandling persisted fields
      change: '- `Behandling.kategori`：旧值 → 请求/推导值，仅变化时保存。 - `Behandling.underkategori`：旧值 → 请求/推导值，仅变化时保存。 - `DbOppgave.erFerdigstilt`：远端已完成时置为 true。 - 远程 Oppgave：可能更新主题和类型。 - 本地主题变更日志：变化且为人工更新时创建。'
      reasonNotState: 源码未证明这些字段构成独立有限业务状态维度
    observations: []
observations:
- objectType: Oppgave
  instanceRole: observedOppgave
  identity:
    input: path.behandlingId
    binding: Oppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: &id001
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt
    lines: 92-112
    fact: HTTP 入口绑定目标参数、执行入口 guard 并委托业务调用链
  - path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/behandlingstema/BehandlingstemaService.kt
    lines: 31-51
    fact: 该方法证明对象读取、业务分支、持久化写入或事务/异步边界
- objectType: DbOppgave
  instanceRole: observedDbOppgave
  identity:
    input: path.behandlingId
    binding: DbOppgave.id 或查询关联键
  reason: 本 Endpoint 对该对象只读取、校验、构造响应或关联异步后续，未确认同步本地状态转移
  evidence: *id001
sourceVerifiedPersistence:
  summary: '- `Behandling.kategori`：旧值 → 请求/推导值，仅变化时保存。 - `Behandling.underkategori`：旧值 → 请求/推导值，仅变化时保存。 - `DbOppgave.erFerdigstilt`：远端已完成时置为 true。 - 远程 Oppgave：可能更新主题和类型。 - 本地主题变更日志：变化且为人工更新时创建。'
  evidence: *id001
transactionFacts:
  boundary: LOCAL_TRANSACTION
  committedBeforeHttpSuccess: true
  rollbackOnLocalFailure: true
  partialSuccessPossible: true
  detail: '- 本地 behandling 保存发生在远程 Oppgave 遍历之前。 - Service 有事务注解；远程调用失败时本地事务通常可能回滚，但此前已经成功 PATCH 的远程 Oppgave 无法随本地事务回滚。 - 多个 Oppgave 循环中间失败时，可能出现部分远程 Oppgave 已更新、后续未更新，而本地数据库最终回滚或未知的部分成功。 - Controller 在 Service 返回后还会组装响应；该阶段失败时本地/远程更新可能已经完成。 - 是否把每个 Oppgave 的循环失败位置作为独立 Scenario。 - 无变化分支是否作为 NO_OP Scenario。 - 远程部分更新、本地回滚是否作为 PARTIAL_FAILURE。'
asyncContinuations:
- boundary: AFTER_HTTP_COMMIT
  facts: '- 对每个未完成本地 Oppgave，读取 Gosys Oppgave。 - 需要变化时 PATCH Gosys Oppgave。 - 当前调用是同步外部调用，不创建异步 Task。'
  endpointCommittedEffectsOnly: true
unresolvedPreStates: []
```

## GET /api/behandlinger/{behandlingId}/personer-med-ugyldig-etterbetalingsperiode

### 1. 基本信息

- Operation ID：`op.http.behandling-controller.hent-personer-med-ugyldig-etterbetalingsperiode`
- Handler：`BehandlingController.hentPersonerMedUgyldigEtterbetalingsperiode`
- 源码入口：`BehandlingController.kt:119`
- 类型：`READ_ONLY`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

比较当前 behandling 与上一个已执行 behandling 的支付份额，找出存在无效追溯支付期的人员，并返回这些人员当前有效的出生号码。

### 3. 输入与前置检查

- 路径：`behandlingId`。
- 校验：对 behandling 的 ACCESS 权限；至少 `VEILEDER` 角色。
- 失败时不执行支付数据查询。
- 证据：`BehandlingController.kt:123-128`。

### 4. 公共执行链

```text
权限校验
→ 读取当前 TilkjentYtelse
→ 读取当前 Behandling
→ 查找上一个已执行 Behandling
→ 若存在，再读取其 TilkjentYtelse
→ 比较当前/历史支付份额和 kravDato
→ 将命中的 Aktør 转为当前有效 fødselsnummer
→ 返回列表
```

### 5. 分支

#### B1：没有上一个已执行 behandling

- 历史支付份额使用空列表。
- 仍根据当前支付份额执行验证计算。

#### B2：存在上一个已执行 behandling，但没有对应 TilkjentYtelse

- 历史支付份额同样使用空列表。

#### B3：存在历史 TilkjentYtelse

- 使用历史和当前支付份额共同计算无效人员。

#### B4：结果为空

- 返回成功响应和空列表。

#### B5：结果非空

- 每个 Aktør 调用 `aktivFødselsnummer()`，返回字符串列表。

任一必需的当前 Behandlung 或当前 TilkjentYtelse 不存在、权限失败或转换失败时，异常传播；该 Endpoint 没有本地恢复逻辑。

证据：`TilkjentYtelseValideringService.kt:81-99`、`BehandlingController.kt:129-137`。

### 6. 状态与数据影响汇总

- 没有本地业务写入。
- 没有 Task/Event 创建。
- 仅执行权限审计、Repository 读取和内存计算。

### 7. 跨服务与异步关系

- 主业务计算未显示跨服务调用。
- `aktivFødselsnummer()` 使用已加载 Aktør 数据；本卡未发现当前路径发起新的远程请求。

### 8. 失败与部分成功

- 全部为读取操作，没有业务部分提交。
- 权限审计本身可能产生审计日志，但不作为业务 Aggregate 状态。

### 9. 组装 Behavior 时需要人工决定的事项

- 该只读 Endpoint 是否需要进入业务 Behavior，取决于 Behavior 是否包含“提交前校验/提示”视角。

### 10. 证据范围与置信度

- 已追踪到支付数据读取、历史处理选择和最终计算调用。
- `finnAktørIderMedUgyldigEtterbetalingsperiode` 的纯计算细节未逐条件展开，因为它不产生持久化或外部影响；如需把具体无效规则建模为决策表，可单独补充。
- 置信度：`HIGH`。
