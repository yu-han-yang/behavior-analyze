# familie-ba-sak Endpoint / Behavior 最小 DSL 契约

版本：`0.2.8`，日期：2026-11-13。第 7 节新增受限审查状态兼容条款。0.2.7 的并行退出规则继续生效。

0.2.7 历史说明（2026-11-12）。步骤 2 可选兼容补充，外审待授权。0.2.0—0.2.6 定义保持各自的原有含义和限制。只有显式使用并行退出汇总的定义迁移到 0.2.7。既有迁移记录继续有效。

本文件只约定表达形式，不声明任何 Endpoint 已完成新提取，也不定义真实 Behavior。
当前用户设计优先于历史交接。只使用一套嵌套 DSL，不增加 `activityModel`，不把对象状态链作为事实来源。

## 1. 权威、身份与文件边界

- 当前工作树 `src` 是事实来源；基线用 `source-manifest.yaml` 的 revision、工作树状态、逐文件 SHA256 和树摘要共同定位。
- `endpoint-facts/definitions/<endpoint-id>.yaml` 是共享 Endpoint 内部流程唯一权威定义。索引、Behavior、Controller 阅读材料和视图不得各维护完整内部 flow。
- `endpoint-facts/index.yaml` 最终只保留 id、definitionRef、handler/source 定位、method/routes 导航及提取/审查摘要；这些投影由定义派生并检验一致性，不独立编辑事实。当前旧索引暂保留为 LEGACY_NAVIGATION。
- `endpoint-facts/controllers/` 当前为历史导航材料，须回到源码核验。未来阅读说明从共享定义派生或引用共享定义；不强制保留旧第 1—11 节编号。
- `behavior-candidates.yaml` 只存候选目标、关系证据和待确认边界；不是已组装 Behavior。
- `assembled-behaviors/behaviors.yaml` 最终只存 Behavior 编排。当前旧版本整体保留为 LEGACY_NOT_MIGRATED，不纳入新完成数。
- `reviews/` 保存证据、检验、修正和待审记录；`views/` 为可再生成的最终阅读/图形视图，不能反向覆盖事实。
- 阶段 0 不创建上述未来定义、候选或视图，也不重写旧状态链。先完成 Endpoint 提取与检验，再组装和检验 Behavior；禁止整仓源码直接生成 Behavior。

Endpoint 以 `source.path + 限定 Controller/handler 签名` 对应一个 operation，而非以每条路由计数。
现有 `op.http.*` operationId 在当前基线中唯一，作为稳定 id 继续使用；后续重命名/移动源码不自动改变 id。
若出现重载或一方法多 HTTP method，先显式补充签名/`methods` 契约并记录迁移，不静默合并。
`method` 当前为单一大写 HTTP method；`routes` 是该 handler 在源码声明的完整路径数组。多路由共用同一个定义，不表示多次调用。
保留声明中的大小写、Unicode、尾斜杠；连接类级与方法级路径只去掉连接处重复分隔符。
用于比对旧索引的 `normalizedRoute` 不是运行时别名证据，不推断 Spring 是否接受另一种尾斜杠形式。
method-route 组合、operation、路由别名分别统计。框架生成的 HEAD/OPTIONS、依赖库自带管理路由不冒充 `src` 中声明的 handler。
所有分类均在事实提取范围内；测试入口的代码位置与运行时是否注册分开记录。

## 2. 共享 Endpoint 文档

以下为元结构示意，尖括号代表待提取内容，不是可用的真实定义。

```yaml
dslVersion: 0.2.0
kind: Endpoint
id: <stable-operation-id>
method: POST
routes: [<source-declared-full-route>]
purpose: <可验证的作用>
source:
  path: src/...
  handler: <qualified-handler-signature>
  lines: {start: 1, end: 2}
  baselineRef: source-manifest.yaml
  treeSha256: <snapshot-digest>
availability: {sourceSet: MAIN, conditions: [], unresolved: []}
inputs: []
outputs: []
flow: []
continuations: []
review:
  extraction: PENDING
  structure: PENDING
  semantics: PENDING
  external: {status: NOT_REQUESTED, evidence: null}
unresolved: []
```

`purpose` 必须来自实际实现，不按方法名推断。认证、绑定、校验、拦截器及响应/异常转换同属入口边界，不能只分析 handler 方法体。
`flow` 按同步执行顺序追到所需 service/repository/实现/扩展函数/回调；不能把未追到的调用写成已确认无效果。
源码证据用 `{path: src/..., handler: ..., lines: {start: n, end: m}}`，相对项目根目录；对无法确定的库/运行时行为保留 UNKNOWN 与 unresolved。

每个 `inputs` 项至少包含：

| 字段 | 语义 |
|---|---|
| id | Endpoint 内唯一的逻辑输入名 |
| location / name / pointer | PATH、QUERY、BODY、HEADER；实际参数名；BODY 内字段用 JSON Pointer，完整 body 用空字符串 |
| type | 源码类型及必要 wire 类型/结构；嵌套对象、集合元素、枚举须可定位到声明 |
| required / nullable | 是否允许缺席与是否允许显式 null 分开；取 true、false 或 UNKNOWN |
| default | `{kind: NONE}`、`{kind: LITERAL, value: ...}` 或 `{kind: EXPRESSION, expression: ..., evaluatedAt: ...}`；不把动态日期写成固定值 |
| validation | 有序规则、执行位置/前提、失败与证据；包括框架绑定、Bean Validation、业务 guard；无校验须有依据 |
| semantics / evidence | 参数含义、来源定位；保留未确定项 |

必要 header（如内容协商、身份上下文）须建模；不能记录真实凭据。PATH 参数不得缺席；Kotlin 可空不自动等于请求字段可选。

每个 `outputs` 项至少包含 `id`、`location`、`pointer`/`name`、`type`、`nullable`、`availableWhen`、`semantics` 和 `evidence`。
`location` 为 RESPONSE_BODY、RESPONSE_HEADER、HTTP_STATUS；空 JSON Pointer 表示整个 body。
必须按真实返回类型标明位置：例如仅在源码证明包装结构时使用 `/data/...`；不默认所有响应都有 `data`。
无 body 用明确的无响应体定义，不能捏造 id 输出。异常映射也要定位，映射未知时 HTTP 状态为 UNKNOWN。
后台产出不属于同步 outputs，应在 continuation 的 outputs 中声明。

`continuations` 每项包含稳定 `id`、触发与关联数据、独立输入输出、执行边界及源码入口。
允许 `{id: ..., definitionRef: ..., with: ...}` 引用共享 continuation；引用必须存在且解析到唯一版本/基线。
独立定义只允许放在 `endpoint-facts/continuations/<id>.yaml`，不得把复用后续复制成多份流程；该目录按实际需要再创建。
内嵌 continuation 的 id 可用 `<endpoint-id>#<continuation-id>` 定位。源码尚未追踪时用 unresolved 定位，不创建看似完成的空 flow。

## 3. Behavior 文档

```yaml
dslVersion: 0.2.0
kind: Behavior
id: <stable-behavior-id>
name: <业务目标名称>
goal: <可观察的完成目标>
inputs: []
requires: []
constraints: []
flow: []
scenarios: []
review:
  assembly: PENDING
  structure: PENDING
  semantics: PENDING
  external: {status: NOT_REQUESTED, evidence: null}
unresolved: []
```

Behavior input 使用 `id/type/required/nullable/default/validation/semantics`，不预先固定到某个 HTTP 参数位置。
`requires` 是进入该目标的已知前提，含表达式、证据和不满足时的结论；不是自动执行的校验或隐藏请求。
`constraints` 记录跨调用的同值、归属、版本及转换约束，注明适用条件、验证依据和违反时处理。无法证明的关系是 unresolved，不编造前置事实。
`scenarios` 每项只描述 `id/pathCondition/expected/flowRefs/evidence`；expected 可含响应、业务结果及效果断言，不另写完整 flow。
一个 Endpoint 可被多个 Behavior 引用；同一 Behavior 中每次调用有独立 CALL id，可多次引用同一 endpointRef。
顺序由 flow 表达，可选由 DECISION 表达，替代由 SWITCH/DECISION 表达，重复由 LOOP 表达；独立目标不得只为覆盖率而强制串联。
现有 Behavior 的名称、边界、数量均不作为约束。目标及编排关系须有证据，不从旧对象状态链或 annotations 导出。

## 4. 流程执行与控制作用域

flow 是有序步骤列表；每步有唯一 `id`、`kind`、说明，必要时有 evidence、效果、失败路径。
id 在所属 Endpoint、Behavior 或 continuation 的整个 flow 树内唯一，以便跨层证据和 scenario 定位。
同级顺序执行。分支列表正常耗尽后合流到外层下一步；空分支必须写 `[]` 并解释为何无动作。
一个执行根指一次 Endpoint 同步请求、一次 Behavior 编排，或一次独立 continuation 执行。
分支、循环和事务是嵌套块，不是新执行根。

| kind | 最小字段及语义 |
|---|---|
| ACTION | `action`（READ/COMPUTE/WRITE/SYNC_CALL）、`target`、`with`、必要 `result`、evidence。Endpoint 内部 service、repository、远端同步调用使用 ACTION；Behavior 中 ACTION 可做编排所需转换/校验，不能复制 Endpoint 内部动作 |
| DECISION | `condition`、`then`、`else`，两侧均存在；条件短路与副作用按源码顺序展开，不能重排求值 |
| SWITCH | `select`、有序 `cases: [{when, flow}]`、必有 `default`；从前向后第一个匹配即执行，不落入后续 case；默认空流亦须显式注明 |
| LOOP | `over`、`item`、可选 `index`、`mode: SEQUENTIAL/PARALLEL`、`body`、`onEmpty`、`exit`、`onItemFailure`；不从集合操作名推断并行 |
| TRANSACTION | `manager`、`propagation`、`scope`、`begin`、`commit`、`rollback`、`body`；逐一给出实际位置、事务规则和证据或 UNKNOWN |
| ASYNC_SCHEDULE | `continuationRef`、`with`、`mechanism`、`durability`、`schedulePoint`、`activation`、关联 id/result；只表示安排后续执行，不能代表后台成功 |
| END | `result`，可含 return 或 raise 的证据；结束当前执行根，不仅结束当前分支/循环 |
| CALL | 仅在 Behavior 跨 Endpoint 编排时使用；见下节。内部函数/HTTP 客户端调用使用 ACTION |

LOOP 的 `over` 求值时机和是否使用快照要说明。item/index 仅 body 及该项失败处理可见；并行时不能引用上一项结果或捏造顺序。
`onEmpty` 明确零项行为，`exit` 明确正常耗尽及源码中的提前退出条件；`onItemFailure` 说明停止/继续/重试、累计结果、已完成项效果和剩余项命运。
并行循环还须说明最大并发（可 UNKNOWN）、等待/取消、失败传播和结果排序，不能把一次失败等同于所有已启动项都未执行。
`control: {kind: BREAK|CONTINUE, target: <enclosing-loop-id>}` 是步骤/失败处理的控制指令，不是额外业务 outcome。
BREAK 只退出目标循环并执行循环后的步骤；CONTINUE 只结束目标循环的当前项。不得跨执行根或跳入非外围循环。

TRANSACTION 是实际本地事务边界，不能为了阅读方便任意包裹动作。
必须区分 REQUIRED 参与已有事务、REQUIRES_NEW 独立提交、只读、无事务与 UNKNOWN，并说明回滚异常规则、被捕获异常、rollback-only 及 commit 失败。
正常结束事务块触发相应提交/参与事务规则；遇到 END、BREAK、CONTINUE 或异常时仍先完成源码对应的事务退出，不得跳过提交/回滚。
END 位于事务内不意味着必然 commit；需结合返回/抛出方式与传播规则。
一个 HTTP 响应失败时，本地先前已提交的独立事务、远端效果与后台调度都可能已存在。
不能推断跨 HTTP CALL 具有共同事务。

ASYNC_SCHEDULE 的 durability 至少区分 PERSISTED_TASK、IN_MEMORY、MESSAGE、UNKNOWN。
`schedulePoint` 区分任务对象构造、保存待提交、提交后可执行、实际线程/协程启动、消息发送确认等源码可证明的点。
持久化任务在本地回滚后可能没有可执行记录；保存任务不等于 worker 已启动，worker 启动不等于已完成。
`activation` 记录触发器、等待提交/消费条件及证据；未知写 UNKNOWN。
continuation 有自己的输入作用域、事务、失败和执行根；其 END 不结束已响应的 HTTP，也不能读取未绑定的请求局部变量。
HTTP 与后台通过显式关联数据联系，不通过隐式控制流连线。异步结果只在之后有真实查询/回调证据时成为新调用的输入。

异常在当前步骤发生后按实际传播路径到最近适用处理边界；未匹配时逐层传播，执行实际事务退出，最终结束当前根。
若框架异常处理器、事务代理或库语义尚未核清，保留 failure 与 UNKNOWN，不能擅自补一个 catch 或正常成功 END。
所有完整定义的路径须正常到 END 或异常传播终点，不能以空 flow 冒充已提取完成。

## 5. 引用、绑定与 CALL 结果

引用值统一用 `{ref: "$..."}`；字面量用 `{literal: ...}`，不靠字符串插值猜测表达式。
标识符引用名使用 `[A-Za-z][A-Za-z0-9_]*`；Endpoint/Behavior 稳定 id 可含连字符/点，作为 endpointRef 等独立字符串解析。

| 引用 | 可用范围 |
|---|---|
| `$behavior.inputs.<id>` | 当前 Behavior 及其 flow 子块 |
| `$endpoint.inputs.<id>` | 当前 Endpoint 同步根；continuation 必须显式接收 |
| `$continuation.inputs.<id>` | 当前 continuation 根 |
| `$calls.<callId>.outputs.<outputId>` | 已执行且满足 output availableWhen 的先前 CALL |
| `$calls.<callId>.result.http.status` 等 | 当前可见调用的结果信封；使用前先判定传输/响应是否存在 |
| `$steps.<stepId>.result.<field>` | 当前根内已完成 ACTION 的已声明结果 |
| `$loop.<loopId>.item` / `.index` | 该循环当前项的 body 及 onItemFailure；外层可见循环也可引用 |

引用必须满足类型、先执行、路径支配和可用条件。仅某一分支产生的值在合流后不可无条件引用；应保留保护条件或通过显式 ACTION 合并/赋默认值并说明语义。
循环中的 CALL 是每项独立实例；静态 `id` 加外围循环迭代键构成运行时实例 id，同一项内用静态 id 解析当前实例。
循环结束后不得直接读取最后一项的 CALL；需在 LOOP 声明 `collect`（值、收集条件、排序、失败项策略），然后引用 `$steps.<loopId>.result.<collectionName>`。
并行各项作用域隔离；同一 endpointRef 的不同 callId 结果不能互换。

条件用明确操作符对象表达：`eq/ne/lt/le/gt/ge/exists/all/any/not`，实参为引用、字面量或嵌套表达式。
`all/any` 从左到右短路；缺席不等于 null；exists 用于检测可用性，其他操作读取不可用值为定义错误。
无法以这些操作符表达的真实源码规则使用 `{predicate: <name>, args: [...], evidence: [...]}`，在定义中解释含义；不使用无法审查的自由代码求值。
转换用 `{transform: <name>, args: [...], evidence: [...]}`，定义输入输出类型和失败条件；不得默认字符串/整数/日期互转。

```yaml
- id: callA
  kind: CALL
  endpointRef: <endpoint-id>
  route: <one-declared-route>
  with:
    path:
      parentId: {ref: "$behavior.inputs.parentId"}
    query: {}
    body: {literal: null} # 仅示意；无 body 时省略 body，不能一律绑定 null
    headers: {}
  constraints: []
  resultHandling:
    cases:
      - when: <明确响应与业务成功条件>
        flow: []
        control: {kind: NEXT}
      - when: <已确认业务或技术失败，不包括仅有未知业务结论>
        flow: []
        control: {kind: PROPAGATE_FAILURE}
    default:
      flow:
        - id: endUnknownCallResult
          kind: END
          result:
            http: {status: NOT_APPLICABLE, bodyPresent: NOT_APPLICABLE}
            business: {status: UNKNOWN, code: null, meaning: 无法确定本次调用是否满足继续条件}
            background: {status: UNKNOWN, continuationRefs: []}
            failures: [] # 实际定义必须保留前序及本次已知失败，不因未知而清空
            effectDisposition: [] # 实际定义必须保留累计效果及未知效果
      control: {kind: END}
```

CALL 仅声明调用 Endpoint 的请求与结果处理，不包含被引用 Endpoint 的内部 flow。route 必须选中该定义的某条声明路由；单路由允许省略并唯一解析。
`with.path/query/headers` 按实际 wire 名绑定；body 可整体绑定，或用 `{fields: [{pointer: "/...", value: ...}]}` 构造；两者互斥。
缺省、缺席和显式 null 三者不同。每个必填值都必须可绑定，PATH 占位符必须全部绑定，header 不存令牌字面值。
输入/输出类型和约束须匹配，参数父子归属不能仅凭数值相同判断。跨调用的同值用 eq 表达，归属关系用有证据的 predicate 表达；更新版本从真实输出取值，不能假设总是加一。

`resultHandling.cases` 为有序首个匹配，default 必须存在，不能遗漏业务失败或传输异常。
每个处理分支明确 flow 和 control：NEXT 继续 CALL 后同级步骤，PROPAGATE_FAILURE 传播当前失败；也可 END，或向外围循环 BREAK/CONTINUE。
END 已执行时不再执行该分支 control。PROPAGATE_FAILURE 只适用于已确认失败，响应业务结果未知时应显式结束 UNKNOWN/标记待审，不能冒充成功。
上述 when 是待实例化的示意，正式定义须替换为契约条件表达式。未知业务结论并不否定已确认技术失败：例如网络超时仍是技术失败，同时保留远端效果 UNKNOWN。default 仅处理尚无法归类的结果，不自动生成新的失败。Behavior 不是 HTTP 服务端，其 END 的 http 为 NOT_APPLICABLE；各 CALL 的真实 HTTP 结果保留在调用记录中。示意中的空 failures/effectDisposition 不表示清除既有信息。
重试须用显式 LOOP/DECISION 描述次数、条件、间隔、幂等及前次效果，不能隐含在 NEXT。
CALL 的 NEXT 只能在明确允许的成功、no-op、可接受业务失败等条件下选择，HTTP 200 本身不构成业务成功条件。
遇到不同 HTTP/业务失败时的继续策略需有业务编排依据；不能为凑完整路径随意忽略错误。

## 6. 结果、效果和失败是不同维度

每个 END、失败路径及 CALL 结果使用可组合 `result` 信封：

```yaml
result:
  http: {status: UNKNOWN, bodyPresent: UNKNOWN} # 可为真实数字；未收到/无 HTTP 则 NOT_RETURNED/NOT_APPLICABLE
  business: {status: UNKNOWN, code: null, meaning: <已知结论>}
  background: {status: NOT_APPLICABLE, continuationRefs: []}
  failures: []
  effectDisposition: []
```

business.status 最小枚举为 SUCCESS、BUSINESS_FAILURE、NO_OP、UNKNOWN、NOT_EVALUATED。
background.status 为 NOT_APPLICABLE、NOT_SCHEDULED、SCHEDULED、STARTED、COMPLETED、FAILED、UNKNOWN；只报告本执行可观察到的阶段。
`failures` 每项含 `kind: BUSINESS/TECHNICAL`、原因、发生步骤、异常/错误码、传播/映射和证据；仅在0.2.4定义中，源码边界只暴露无法区分业务/技术类别的宽泛异常捕获时可使用 `kind: UNKNOWN`，且须说明捕获类型与不可区分的源码依据，不得借此表示未完成源码追踪或可确定的普通错误。可同时有多个失败（例如业务失败包装响应时又出技术异常）。
HTTP 状态、响应业务结论、后台状态分别记录；技术失败不擦除已知业务结论或已发生效果。
业务异步请求成功不等于后台 COMPLETED。若只知道后台已安排，就只记录 SCHEDULED。
`outcome` 一词仅指业务结论，不作为控制流字段；不使用 CONTINUE、BREAK、EARLY_RETURN 表示业务 outcome。
部分失败通过 failures 与效果处置同时表达，不能仅写一个 PARTIAL_FAILURE 就丢失失败原因、已提交或已保留效果。

效果挂在实际产生效果的步骤，不集中搬到 flow 后；每项有稳定 id、目标、动作、出现条件和 evidence：

- `localEffects`：本地持久化变更及所属事务；纯读取/内存计算写在 ACTION 结果中。
- `externalEffects`：远端请求及其可确认影响；必须区分“请求已发送”“远端确认成功”“结果未知”，网络超时不能直接等于远端未写入。
- `asyncEffects`：任务/消息/协程安排及实际已知状态；关联 continuationRef、任务身份或关联键。

`effectDisposition` 用 effectRef 指回效果实例，并有 `state: COMMITTED/ROLLED_BACK/RETAINED/NOT_EXECUTED/UNKNOWN`、`when`、原因与证据。效果定义 ID 在所属 Endpoint 或 continuation 内唯一；同一效果定义在不同调用中是不同实例。

effectRef 使用对象结构，避免依靠字符串拼接猜测作用域：

```yaml
effectDisposition:
  - effectRef:
      definitionRef: <endpoint-id>
      effectId: saveRecord
      callId: firstUpdate
      iterations: []
    state: COMMITTED
    when: <该调用的本地事务已确认提交>
  - effectRef:
      definitionRef: <endpoint-id>
      effectId: saveRecord
      callId: secondUpdate
      iterations: []
    state: ROLLED_BACK
    when: <后一次调用的本地事务已确认回滚>
```

definitionRef 解析到效果所属定义；内嵌 continuation 可用已有的 <endpoint-id>#<continuation-id>。Endpoint/continuation 内部描述当前执行的效果时，callId 可省略，表示当前执行实例；Behavior 汇总已执行或尚未执行的 CALL 效果时，callId 必填。此处 callId 是调用实例的静态步骤 ID，不是 endpointRef。
iterations 是从外到内的循环选择器列表，每项为 {loopId: ..., index: <零基迭代序号或契约引用>}；非循环为 []。index 表示执行迭代序号，不以可能重复的业务 item 值代替；嵌套循环须包含全部外围循环。Endpoint 内部循环效果也需相应选择器。只表达某个受条件约束的当前迭代时可用循环 index 引用；跨循环汇总必须使用显式 collect 或量化规则，不以省略 iterations 暗指全部迭代。
continuation 的多次执行还需 executionId（真实任务、消息或执行关联键）；相关联键不可得时明确 unresolved，不能把多次重试或多个后台实例合并为一个效果实例。引用校验须核对 definitionRef、effectId、callId、循环和执行关联是否一致。
COMMITTED 用于已完成本地提交，ROLLED_BACK 用于确认回滚；RETAINED 表示已确认保留的远端/独立事务/已启动后续效果；NOT_EXECUTED 用于尚未执行的步骤；无法证明必须 UNKNOWN。
在事务中提交前使用效果的 `phase: PENDING_COMMIT`，不能提前记 COMMITTED；最终处置由事务退出/失败路径确定。
失败步骤自身是否留下效果、先前步骤效果、剩余未执行步骤分别记录；不把三者合成同一个状态。
异步任务若与本地事务一同持久化，其调度效果可能 ROLLED_BACK；独立线程已启动的后续不能无证据随本地回滚。

`onFailure` 是对真实失败路径的描述，不自动断言存在源码 catch。每项至少含：

```yaml
onFailure:
  - when: <精确失败位置/类型/条件>
    handling: PROPAGATE # 或 SOURCE_CATCH、FRAMEWORK_HANDLER；须有对应证据
    handlerEvidence: []
    result: <保留失败原因及效果处置的信封>
    control: {kind: PROPAGATE_FAILURE}
```

SOURCE_CATCH 必须有真实捕获分支，FRAMEWORK_HANDLER 必须定位真实映射；PROPAGATE 允许本地无 catch。
异常捕获后是否继续、重抛、补偿、重试按源码分别表达；补偿是新 ACTION，不能伪装成远端 rollback。
库/数据库规则无法确认时写 unresolved，并保留 UNKNOWN 处置，不制造一条确定失败路径。

## 7. 最小检验与审查状态

结构检查：YAML 可解析、id 唯一、引用可解析、kind/必需字段完整、两侧分支/默认分支齐全、CALL 实例不冲突、路由绑定完整、作用域和前向引用合法、效果引用存在。
语义审查：源码调用顺序、短路/提前返回、真实响应位置、权限/校验、空/多项循环及失败位置、事务范围/提交回滚、远端与后台保留效果、业务失败后的 CALL 策略。
审查需覆盖条件路径及反例；格式通过不能等同于语义正确。当前契约为 Markdown 规范，尚未提供完整 DSL schema/自动语义验证器。

Endpoint `review.extraction`：PENDING、IN_PROGRESS、SOURCE_TRACED、NEEDS_REVIEW。
Behavior 用 `review.assembly` 同枚举（SOURCE_TRACED 表示编排关系有证据，不表示从整仓直接生成）。
`structure`：PENDING、PASS、FAIL；`semantics`：PENDING、INTERNAL_REVIEWED、NEEDS_REVIEW。
extraction 只表示源码追踪完成度：尚未开始为 PENDING，未追完为 IN_PROGRESS，已完成所需可见调用链追踪为 SOURCE_TRACED；NEEDS_REVIEW 仅用于必须先解决才能继续追踪的来源/实现歧义，不能替代未完成工作。已追踪但存在已界定的运行时未知项，仍可为 SOURCE_TRACED，未知项记入 unresolved，语义状态可为 NEEDS_REVIEW。
`external.status`：NOT_REQUESTED、PENDING、PASSED、CHANGES_REQUESTED；PASSED 必须有外部审查证据及审查人/时间/范围，不得由本次执行自行授予。
旧索引 SOURCE_TRACED 不自动提升任何新状态。每个 unresolved 含 id、问题、证据边界、是否阻塞、下一步与状态。

逐定义组装门槛：新定义存在、基线一致、extraction=SOURCE_TRACED、structure=PASS 且没有影响本次使用的阻塞 unresolved；并满足以下一项：
- semantics=INTERNAL_REVIEWED，已完成相应源码语义检查。
- semantics=NEEDS_REVIEW，但语义检查记录已完成，剩余问题均已界定为非阻塞，并逐项记录适用范围、禁止依赖的未知结论及允许使用的输入/输出/路径。
第二种是受限使用，不计为完全语义通过；Behavior 必须保留这些限制。没有语义检查记录、未追完调用链或错误影响必需参数/控制流时，不得按非阻塞放行。未知项是否阻塞必须相对于具体候选/调用判断，原先非阻塞的问题在新用途下可能成为阻塞。

### 兼容条款 v0.2.8

`review.semantics: INTERNAL_REVIEWED_WITH_LIMITS` 可走第 7 节受限使用路径。适用于 Stage 3 及后续组装中引用的已审 Endpoint 和 continuation。必须同时满足以下条件。

- 共享定义存在，源码基线一致，且定义实际声明 `extraction: SOURCE_TRACED`、`structure: PASS`。已知严格解析错误须先隔离或修复。个人审查结论不能替代定义的追踪状态。
- 对应的 Stage 2 个人审查记录完整、可解析且与当前受审定义一致。逐用途写明允许的路径、输入、输出及可用条件，并引用个人记录中的用途限制、相关 unresolved 和禁止依赖的结论。
- 当前用途无阻塞性未知。源码可见参数与响应 DTO 只证明相应源码边界。HTTP wire、提交与跨请求可见性、任务派发及执行、外部投递分别举证。任一必需条件不成立或值不可用，跳过该关系的组装采用。
- 候选关系的组装判定须读取两端用途记录与关系级限制。关系级阻塞优先于通用源码路径放行。直接服务调用留在生产执行根，共享源码定位不触发目标 HTTP。仅可观察的保存点不展开 worker。旧声明未采用时不得转换为文件引用或调用边。

本条仅增补审查门槛，保持已审定义的原字段、声明版本和运行语义。未追完的定义仍仅定位。其余第 7 节门槛继续适用。

阶段门槛另行维护，不与上述定义门槛混为一谈：reconstruction-progress.yaml 的 stages 固定包含 stage0 到 stage6，各自记录执行状态、结构/语义检查范围、externalReview 和 handoffRef。当前用户要求每阶段在外部审查后再进入下一阶段，故下一阶段要求前一阶段 externalReview.status=PASSED 且有证据；执行者完成修正和内部复检不能自行把外部审查改为 PASSED。CHANGES_REQUESTED 的修正可另记 remediation.status=VERIFIED_INTERNAL，等待外部复审。不得把步骤 1 完成等同于步骤 2 的全量验证完成，也不得跳过步骤 3 或 5。
所有阶段的 source 基线检查使用审计工具 --verify-source。--verify 只用于步骤 0 初始提取快照（仍无新定义），不作为后续通用门槛；--verify-preserved 单独检查最初记录的旧文件，后续有意迁移旧文件时应保留迁移证据，不能将其与源码漂移混为一谈。

## 8. 实例验证、版本和迁移

0.2.0 只覆盖已确认需求。全项目范围内先用少量真实 Endpoint 批次验证请求/响应、提前返回、事务与外部部分失败、任务持久化和启动差异、集合失败及多路由，然后继续全部 Endpoint；之后再验证多 CALL 的引用/参数传递。初始小批次不是将试验范围缩减为等待流程。
这些是后续阶段输入，本阶段没有执行这些提取或 Behavior 组装。
遇到一般事实错误只修定义并复检，不改提示词全量重生成。只有系统性来源错误或真实结构缺口才调整契约。
每次变更记录版本、原因、旧新字段/语义、受影响定义与视图、迁移方式、须重做的检验与审查；稳定 id 不随格式升级重分配。
删除/改义字段升次版本并列明迁移；可选兼容补充升修订版本。历史产物保留到明确迁移决策，本阶段不删除、不覆写、不批量转状态。

### 0.1.0 → 0.2.0

- 修正 CALL 的未知结果默认路径，已确认失败单列处理。
- effectRef 从未限定引用改为定义/调用/迭代/执行实例的结构化引用。
- 分离追踪完成度、未解决事项和受限组装条件，补齐七阶段外部审查门槛。
- 构建/依赖版本缺失见 source-manifest.yaml 的 dependencyBaseline；受依赖版本影响的断言保留 UNKNOWN，不凭本机或最新公开版本推断。
- 当前新 Endpoint/Behavior 定义均为零，因此只迁移契约示意和进度版本；没有真实业务定义需要重生成。后续提示词补充见 reviews/follow-up-prompt-adjustments.md。

### 0.2.1：同步复合 ACTION 的 catch 作用域

ACTION 可选增加 `flow`（非空执行步骤数组），只表达源码真实同步方法/try 的内部顺序，不产生新事务、线程、HTTP 或 Endpoint 身份。其 action/target/with/evidence 仍必填；子步骤遵守原 id、引用、效果规则。外层 with 是显式方法参数绑定，内部仅使用已绑定输入或支配的结果，不能从另一个执行根隐式取值。

该 ACTION 的 `onFailure` 捕获在其 flow 中向外传播、符合真实 catch 类型的失败（按源码顺序首次匹配）；内层已处理的失败不再次触发外层。捕获发生后跳过 flow 剩余步骤，执行对应 onFailure.flow（如有），再依其 control 返回 ACTION 后下一兄弟、结束或继续传播。onFailure.flow 不可无保护读取失败步骤或未执行步骤的结果。正常结果与 catch 回退结果若在后续使用，必须由该 ACTION 声明 result 与两条绑定来源；onFailure 的控制不等于业务结论。没有匹配的 catch 时逐层传播并退出实际事务。失败信封和 prior effects 不被回退结果清除。

真实案例：ForvalterService.validerOpphørsdatoIUtbetalingsoppdrag 的 decode 在 try 外，try 内分支/循环的 Exception 被 catch 返回 false/诊断 DTO；JournalføringService 的远端更新、日志、远端完成和任务完成位于同一个 runCatching，失败后再查询已完成状态。不得用任意 TRANSACTION 节点充当 try，也不得对整个 Endpoint 添加源码不存在的 catch。

兼容性：0.2.0 不使用 ACTION.flow 时语义不变。0.2.1 仅迁移采用该字段的定义；所有检查器遍历必须包含 ACTION.flow 与 onFailure.flow，重新检查跳转、结果绑定和效果保留。此补充不引入 activityModel 或 Behavior。


### 0.2.2：已发生循环效果的显式量化

仅汇总真实已发生循环实例时，effectDisposition 项可增加 quantification.forEach 数组，每项为 {variable: <ASCII标识符>, loopId: <真实循环id>, domain: REACHED_ITERATIONS 或 COMPLETED_ITERATIONS}。REACHED_ITERATIONS 包括已开始且可能失败的当前项；COMPLETED_ITERATIONS 仅包括正常完成的 body 项。按外层到内层声明，内层域限定于当前外层选择的已发生实例；零项产生零条处置，不推导不存在的实例。quantification 只展开选择器，不产生执行/重试/提交。

effectRef.iterations 相同顺序使用 {loopId: ..., index: {ref: "$quantifiers.<variable>"}}。此命名空间只在该 effectDisposition 项的 effectRef/when 中有效，不可用于输入/flow控制，也不可指代未声明变量。when 仍须区分成功提交、事务失败、捕获后继续及远端未知；不能把 reached 当 committed。后台 executionId 仍为真实任务/运行关联，缺失时记 unresolved，不把多个执行合并。SOURCE_CATCH 不清除原失败或先前远端效果。

兼容性：不使用量化选择器的0.2.0/0.2.1定义不变；采用量化的定义升为0.2.2并重新核对loopId、嵌套顺序、域、异常路径和phase。案例：EØS schema subscriber循环及persons/citizenships嵌套读取/效果汇总。迁移见 reviews/stage-1-contract-migration-0.2.2.yaml。

### 0.2.3：源 catch 局部绑定与显式失败前缀

本修订只增加 `sourceLocal` 值形式及其可选失败回调参数证据、ACTION/LOOP 的 typed FailureCollection 收集、可组合 `result.failureCollections` 和规范化 `failure.occurrence`。不增加 step kind、执行根、事务或隐式全局失败 ledger。未采用这些字段的旧定义不获得前缀可见性、自动聚合或新的失败身份解释；既有0.2.1 catch 与0.2.2 effect量化规则不变。

**真实 catch 参数。** `{sourceLocal: e}` 只可作为已有 READ ACTION 的 `with` 值，读取当前 SOURCE_CATCH 的真实局部参数本身。handlerEvidence 与该 READ evidence 须定位真实参数名称和类型；READ 的 result 明确绑定该异常值，不提前读取 message、调用方法或执行转换。参数不使用时无需新增 READ；需要绑定时在实际词法位置、首次消费者之前绑定，不要求每个 catch 无条件插入第一项 READ。PROPAGATE/FRAMEWORK_HANDLER 不能伪造源参数；嵌套同名参数按最近实际 catch 解析。

该 READ 的普通 `$steps.<id>.result.<field>` 只在对应 catch flow 及其词法子块中可见，并须先执行；另一 handler、正常 try 分支、另一迭代或执行根不可直接读取。原源码参数、外围输入/循环参数仍按原作用域绑定，不能改为读取失败 ACTION 的普通返回值。实际源码若从 catch 返回异常对象或诊断值，可经包围 ACTION 已声明且有源证据的 caught result 显式输出；这不扩张原局部 READ 的作用域。handler 的新失败逃逸该已进入的 catch；只有其 flow 正常结束才执行 NEXT。

**真实失败处理回调。** SOURCE_CATCH 也可描述源码实际选择的失败回调（不声明存在 literal catch）。这种局部 READ 的参数须由对应 onFailure 的可选 `parameterBinding` 明确定位：

```yaml
parameterBinding:
  kind: FAILURE_CALLBACK
  name: it
  type: Throwable
  implicit: true
  signature: "kotlin.Result.fold.onFailure: (Throwable) -> R"
  evidence: [{path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggController.kt, handler: fold.onFailure, lines: {start: 33, end: 35}}]
  callEvidence: [{path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggController.kt, handler: Result.runCatching.fold, lines: {start: 30, end: 36}}]
  consumerEvidence: [{path: src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggController.kt, handler: badRequest argument, lines: {start: 34, end: 34}}]
  typeEvidence: [{path: src/main/kotlin/no/nav/familie/ba/sak/common/RessursUtils.kt, handler: badRequest, lines: {start: 16, end: 17}}]
  consumer: {qualifiedName: no.nav.familie.ba.sak.common.RessursUtils.badRequest, parameter: throwable, argumentIndex: 1}
```

evidence 与 handlerEvidence 须定位同一个真实回调；callEvidence 定位选择该回调的实际调用/受保护计算；consumerEvidence 定位参数真实使用及词法作用域，typeEvidence 定位已解析消费者参数类型。signature 必须是已解析 API 的失败回调签名，不能单由消费者接受 Throwable 推断参数的精确类型，更不能单由字符串 onFailure 推断有参数。显式 lambda 参数按源码 name/type 和 `implicit: false` 绑定；隐式参数只有实际允许 it、未被内层 lambda 遮蔽时可用。未知 API/重载/类型来源须留待审，不猜测。literal catch 的既有无 parameterBinding 规则保持有效。

例如 LoggController30–36 的 runCatching 只获取查询 Result；fold 的 onSuccess 包装和 onFailure 的 badRequest 调用均在该查询保护之外。`{sourceLocal: it}` READ 将真实 Throwable 传给 badRequest 的 throwable 参数，并沿 RessursUtils16–17、47–58 的实际调用传给 Sentry；不能凭空换成 e 或读取失败 queryLogs 的普通 result。回调自身/正常分支的新失败不会重新选择同一失败回调；parameterBinding 只补充参数出处，不扩大 ACTION.flow/catch 保护。类型、普通结果合流、失败/效果保留与原词法作用域规则均不变。

**真实新失败槽。** 沿用结构化 failure 的 `kind/reason/step/exception/propagation/evidence`。静态槽可位于实际产生步骤的 `onFailure.result.failures`，也可位于有实际 throw 证据的终止 `END.result.failures`（END 的 raise 及其源作用域须明确）。发生槽的 `failure.step` 等于实际产生步骤；新增事件仅在其对应失败条件真实发生时登记，先于 handler 执行和失败信封求值。正常 END 中的静态 failure 不能凭声明自行产生事件。

展开的复合 ACTION/事务不把子步骤已传播的异常重新标为自身新失败。实际 with/over 求值、事务 begin/flush/commit/rollback/exit 等 owner 自身新失败可归属 owner，但须用精确 when 与来源证据区别于 body 纯传播。库内部不可见时可用真实调用边界为来源，细节 UNKNOWN。同一失败的重抛/映射/框架转换保留原身份；静态传播信封引用 collection，或显式引用已具有同一 occurrence 的原 failure，不制造新槽。handler 内 warn、异常属性读取、集合 add 或后续 guard 新抛出的异常有自己的实际源槽；是否可能发生及异常类型仍须源审。

**收集声明。** LOOP 原有普通业务 collect 不变。复合 ACTION 可选增加 collect，只接受下述类型；LOOP 可并列声明此类型：

```yaml
collect:
  caughtFailures:
    type: FailureCollection
    sources: [checkPrevious, cannotCorrectThrow, controllerWarn, addFailure]
    availability: REACHED_PREFIX
result:
  caughtFailures: {type: FailureCollection, nullable: false}
```

`sources` 是非空、无重复、解析到合法新失败槽的 step id 列表；源须等于 owner 或在其真实执行子树中，包含实际 handler 子树。它不接受通配符、普通业务 result、另一 collection 或未声明异常。不要求每个局部 collector 选择全部子树槽；但最终失败覆盖须涵盖当前路径所有真实新事件。collector 只观察这些源真实发生的新失败；重传播不重复发射。此修订限 SEQUENTIAL owner/外围及来源循环；PARALLEL 的时序和快照规则未定义，不从0.2.2量化推导。

owner 被调度进入时、其 with/over 求值前初始化空 collection；未进入时不存在，exists 为 false。源匹配的新事件立即进入所有已进入且覆盖该源的显式 collectors，不等待本项或 owner 正常返回。REACHED_PREFIX 读取为当时不可变快照；后续事件不倒写既有信封。中途退出包含当前未完成项已发生事件、以前已捕获事件和完成项事件，未开始项贡献零条；零项/正常 BREAK/CONTINUE 不制造或清除事件。owner 自身新失败先登记，再求自身 onFailure 的 prefix 信封。

只有声明了匹配 `result.<name>.type: FailureCollection`、`nullable: false` 和 `availability: REACHED_PREFIX` 的 `$steps.owner.result.name` 在 owner 未完成/失败时可用。普通返回值、DTO、save结果及普通 LOOP.collect 仍须正常完成。外层读取可能未进入的内层 collector 仍须 exists/路径支配；可选择在已进入的外层显式声明同源 collector。任何 sources 都不依赖 collection 值，不发生循环求值。

**发生身份与组合。** FailureCollection 元素是 structured failure 加运行时生成的 occurrence：

```yaml
occurrence:
  definitionRef: <current-root-definition-id>
  stepId: <actual-origin-step-id>
  iterations: [{loopId: <outer-to-inner-loop-id>, index: <actual-zero-based-index>}]
  ordinal: <root-local-monotonic-new-failure-sequence-number>
```

静态作者不预填运行次数/index/ordinal；生成规范化实例时 stepId 等于 failure.step，iterations 包含全部外围循环实际 index，非循环为[]，仅真实新失败递增 ordinal。identity 限当前真实执行实例；跨请求/重试保存与组合须额外携带真实根执行关联，不以 definitionRef 合并不同请求。按业务ID、message、Throwable地址或PairSet去重均错误。活跃失败经重抛/有证据的包装映射仍是一个 occurrence；处理完成后的新 guard throw、handler自身新异常、或同一对象之后独立重新抛出是新的 occurrence。映射链可保留传播证据，不覆写原来源事实。

可组合结果信封可增加 `failureCollections: [{ref: "$steps.owner.result.caughtFailures"}]`；每项仅引用可用的 typed collection 快照。它是建模来源而非 HTTP body 字段。规范化将本地已发生 failures 与显式快照按 ordinal 排序；同一 occurrence 的同一事件只输出一份，原来源事实/identity冲突必须报错，不能后者覆盖前者。重复传播观察可合并有证据的处理链，不能因此改写原 kind、step、reason、异常来源。`failures: []` 且无引用仍表示零条本地记录，检查器不偷偷补齐。

每个可达末端和传播结果都须保留该路径已发生的全部失败；handler新异常、事务exit新失败、最后wrapper失败也在覆盖范围内。末端不能以未完成的普通 result 代替已初始化prefix；失败聚合不代表业务成功，也不清除任何 prior effects。effectDisposition 独立按实际提交/保留/UNKNOWN证据处理；0.2.2 quantification/$quantifiers 不适用于 failures 或 FailureCollection。

有限检查见 `reviews/stage-2-failure-collection-check.py`：版本门槛、显式来源/局部作用域/前缀可用性及固定离线反例。它不是完整DSL schema、源码提取器或事务/SDK语义证明；检查通过不提升外审、阶段或正式定义完成状态。迁移由各 owner 逐定义处理实际绑定、全部失败路径与effects；本次不批量升级或改写历史定义/检查器。


### 0.2.4：宽泛异常捕获的类别未知

0.2.4仅增加失败事件的 `kind: UNKNOWN`。它表示源码明确捕获了异常，但该边界不区分业务异常和技术异常；必须保留实际捕获步骤、异常父类型、catch 后控制行为和来源证据。若源码或同一根流程已区分具体业务/技术异常，应使用相应类别，不能用UNKNOWN绕过事实错误、缺失分支或未完成审查。旧定义无需升级；只使用该新类别的定义采用 `dslVersion: 0.2.4`。
### 0.2.5：同步纯状态固定点与分支结果绑定

`FIXPOINT` 是同步、纯计算控制块，用于源码中按新状态递归/迭代直到稳定条件的函数。必需字段为 `initialState`、`test`、`condition`、`body`、`nextState`、`result`、`exit` 与 `failure`。

- `initialState` 对每个具名状态提供 `{type, value, evidence}`；值在首次 test 前求值。
- 每轮先且只执行一次 `test`；它有 `target/with/result/evidence`，可返回 nullable candidate。`condition` 在同一轮 test 后求值。真值运行 body，假值正常退出并保留当前 state；零轮时结果即 initialState。
- body 内 `$fixpoint.<id>.state.<field>` 只读当前轮输入状态，`$fixpoint.<id>.test.result.<field>` 只读该轮已执行 test 的结果。正常完成 body 后，`nextState` 同步替换声明的全部状态字段，开始下一轮。body/test 失败按 `failure` 传播，不应用 nextState，也不隐式重试、回滚其他执行根或创建效果。
- `result` 显式映射正常退出后的最终 state。`exit` 描述源码退出谓词及有限性/迭代上界证据；未证明最大次数时不得编造次数或穷举交错。
- 该纯 FIXPOINT 不得包含 WRITE、SYNC_CALL、ASYNC_SCHEDULE、TRANSACTION、CALL 或任何 `localEffects/externalEffects/asyncEffects`。具有副作用的递归需使用有真实迭代实例/效果作用域的另一种建模，并记录契约缺口；不可套用纯状态语义。
- `DECISION.result.<name>` 既有 condition-keyed `bindings` 形式保持原语义；0.2.5 另可声明 `{type, then, else}` 形式。后者每侧值只在对应分支正常完成时求值，必须来源于该侧已执行并声明该字段的结果或字面量；仅所选分支可用，任何END/失败路径都不会产出合流值。不得从未执行分支取值。

引用增加词法作用域 `$fixpoint.<id>.state.<field>` 和 `$fixpoint.<id>.test.result.<field>`，仅对该 FIXPOINT 的 condition/body 有效。引用须满足先执行与状态轮次规则。使用 FIXPOINT 或 DECISION.result 的新 `then/else` 形式的定义升至 0.2.5；只使用既有 `bindings` 形式的定义保持旧版本语义。迁移和受影响范围见 `reviews/stage-2-contract-migration-0.2.5.yaml`。

### 0.2.6：SWITCH 分支值合流

`SWITCH` 可选声明 `result.<name>`，仅把实际选中的有序 case 或 default 中已正常产生的分支值带到 SWITCH 后续同级步骤。每项形状为 `{type, nullable, cases, default}`；`cases` 必须与 `SWITCH.cases` 数量、顺序及 `when` 完全对应，每个 `from` 必须引用该 case flow 内已声明且正常产生的字段；`default` 必须引用 `default.flow` 内已声明且正常产生的字段。仅所选分支的 `from` 求值；未选分支、END 或失败不生成合流结果。不得读取另一 case 或 default 的局部结果。对于有不同分支值类型的源码，以实际调用者接受的共同类型标注，并用源码证据确认各分支值可赋给该类型。该结果只表达源码原有的同步 when/switch 值，不改变首个匹配、默认选择、异常传播或事务语义。

使用 `SWITCH.result` 的定义采用 `dslVersion: 0.2.6`；不使用该字段的 0.2.0—0.2.5 定义保持原有语义。检查器必须验证 case 一一对应、from 来源处于所选分支、字段存在、default 来源处于 default.flow，并在后续引用中只暴露 SWITCH.result，而不暴露分支局部字段。迁移见 `reviews/stage-2-contract-migration-0.2.6.yaml`。

### 0.2.7：并行退出失败快照

仅对 `dslVersion: 0.2.7` 开放。最小支持形态是当前执行根直属的复合 ACTION、一个具名的 `mode: PARALLEL` LOOP，以及同一 ACTION 的正常 END 和传播失败出口。指定 LOOP 必须位于到正常 END 的顺序路径上，可经过 TRANSACTION.body，不能经条件分支或 handler 进入。其他并行拓扑不在本增量范围内。旧版 `REACHED_PREFIX` 及其顺序限制继续适用，包括在 0.2.7 中继续使用它的声明。

```yaml
collect:
  requestFailures:
    type: FailureCollection
    availability: PARALLEL_EXIT
    parallelLoop: cases
    sources: [caseRepository, warning, caseTransaction, controllerTransaction]
result:
  requestFailures: {type: FailureCollection, nullable: false}
```

示例中的 `sources` 是显式枚举的来源槽。实际声明必须覆盖该复合 ACTION 所有已建模的来源槽，只能使用该 ACTION 自身或其执行子树中的来源。跨并行迭代的来源必须属于指定 LOOP，可包含嵌套顺序迭代。普通返回值、效果选择器和已传播的异常不是来源槽。

进入 owner 时初始化当前执行根的独立集合。每个实际新失败发生时原子登记，先于其捕获或传播。登记和读取以同一个可见性边界线性化。每次读取生成不可变快照，只包含该执行根指定来源中已经发生且在该读取点可见的事件。读取后的新事件不回写旧快照。序号仅用于执行根内的唯一身份和稳定展示，不推导线程顺序、完成顺序或跨线程因果关系。

正常读取只在指定终端遍历、外层同步调用及其事务正常返回之后的 owner 正常 END。正常 forEach 完成时，所有已处理项的真实捕获均已登记。异常读取只在失败从 owner 传播的结果信封，含遍历前失败、遍历传播、catch 自身新失败和退出事务自身新失败。异常快照可以包含其他已经启动项在读取点可见的事件。对其余项的启动、继续运行或取消保持未知。

两个出口均通过现有 `result.failureCollections: [{ref: "$steps.owner.result.requestFailures"}]` 引用同一声明。该引用只用于这两个出口的审查结果信封，不在普通参数、循环体或局部处理信封中读取，不改变 HTTP 输出。局部捕获和传播只携带同一发生身份，归并后的请求信封保留这些失败。只有实际独立发生的新失败取得新身份，包括 catch 执行中发生的新失败。

发生身份沿用 0.2.3 的规则，包含执行根、实际来源和从外到内的完整迭代下标。最外层下标是原始列表位置，等值输入不合并。重新捕获、包装或传播保留原身份。同一身份只汇总一次。若界面按下标排序，仅用于展示。效果处置继续使用现行量化规则，和失败快照分别判定，不根据失败快照推断独立事务提交、回滚、取消或远端撤销。


### 0.2.8：受限审查状态兼容

新增第 7 节受限组装路径，适用 Stage 3 候选清册与后续用途判断。Stage 2 受审定义和历史检查器无需迁移。复核受影响的定义状态、个人记录、关系参数可用性及反例，并由 Stage 3 独立外审确认本条使用范围。
