# familie-ba-sak 多 CALL Ground Truth v1 验收

源码 revision `07df01fce9192507bb9114e052e086fd794a44dc`。共享契约 v0.2.8。版本内补充见 [contract-delta.md](contract-delta.md)。Stage 2–6 受审证据从原台账引用。版本清册记录原阶段文件的 SHA-256。

| 指标 | 数量 |
| --- | ---: |
| 本版正式业务目标 | 10 |
| 多 CALL Behavior | 10 |
| 去重 HTTP Endpoint | 19 |
| 有证据的跨请求关系 | 13 |
| 待证关系 | 29 |
| 逐项处置的旧候选 | 62 |
| 映射的旧 Behavior | 141 |
| 筛查的定义 | 209（170 个 HTTP、39 个 continuation） |
| 离线执行场景 | 41 |
| 离线到达至少两个 HTTP CALL | 25 |
| 离线到达至少两个 HTTP CALL 且成功 | 13（12 种调用序列） |

| 业务目标 | 成功序列中的 HTTP CALL 数 | 继续条件和完成观测 |
| --- | ---: | --- |
| 暂停并恢复 | 2 或 3 | 同一处理及等待行，独立读核对活跃状态、可选调整和恢复落地 |
| 获取或创建案件后创建处理 | 2 | 先核对 typed 案件归属，再将 Long 绑定到处理请求，普通处理进入登记步骤 |
| 在可信案件上创建技术处理并读回 | 2 | 测试预置案件 Long，按申请人读回同一案件及新处理 |
| 提交复核后人工批准 | 2 | 同一处理达到 `FATTER_VEDTAK / BESLUTTE_VEDTAK`，由另一身份批准。既有 HTTP 测试覆盖系统提交、人工批准 |
| 归档首次申请来件并核对案件 | 2 | typed String 案件号转为 Long，读回案件和待登记处理 |
| 初始化并登记首次申请 | 2 | 由创建响应取得处理 ID，登记后进入资格评估 |
| 补齐资格评估并推导办理结果 | 3 或 4（本次两个固定见证） | 逐项按夹具更新，校验实际步骤，再推导并核对应付额 |
| 推导结果后保存不追偿选择 | 2 | 进入追偿评估并以完整显式 DTO 保存，从返回值核对已存选择及理由 |
| 新增并填写支付份额调整 | 2 | typed 响应定位唯一空草稿，按同一记录 ID 更新 |
| 终止误建立的处理并读回日志 | 2 | 同一处理进入终止状态，日志查询核对新记录 |

[behaviors.yaml](behaviors.yaml) 是编排权威。[evidence.yaml](evidence.yaml) 标明关系来源、消费者前提、夹具、解码与探针。[operation-mapping.yaml](operation-mapping.yaml) 逐项映射旧验收用法并保留其范围。[pending.yaml](pending.yaml) 记录缺口和关闭条件。Stage 5 中案件 ID 传处理及提交后人工决定两条原阻塞关系，在本版按既有 HTTP 测试的受限成功路径采用。任意原始报文客户端、其它角色或分支须补足相应证据。

## 核验边界

- 源码与历史交付。Stage 0 源码基线与固定依赖元数据 PASS，解析后的依赖版本和完整运行构建仍未确立。Stage 6 检查 PASS，37 个原文件可再生成且字节一致。
- 离线。本目录 `check.py` 验证基线哈希、路由、声明的引用及离线场景中已达的路径、必需绑定、同一处理 ID 和实际调用序列。反例包括HTTP 200 的业务拒绝、生产值缺席或类型错误、案件归属或处理 ID 不匹配、后续失败、无信封、结果未知、Long 溢出、循环第二项失败、同一复核身份、追偿推进但选择未保存。另检查已确认技术失败与源码已处理的局部失败在前缀中均可定位。各次原始信封与调用迭代身份作为结果保留。
- 后续运行。使用固定版本 Spring/PostgreSQL、测试 OAuth 与模拟外部依赖重新运行已有 HTTP 场景。为等待路径补跑真正的独立请求和只读探针事务。为双人工 token 的审批校准补跑真实 HTTP。需要原始 JSON 或 worker 的路径按待证项关闭；本轮无 HTTP 或 worker 运行观测。标为源码证据的断言与观察、测试自身断言的差异在证据文件保留。

从项目根复跑：

```sh
python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-0-audit.py --verify-source
python3 -B ground-truth/projects/familie-ba-sak/reviews/stage-6-check.py
python3 -B ground-truth/projects/familie-ba-sak/assembled-behaviors/multi-call-v1/check.py
```

## 独立复审

首轮发现及整改、定向复验结论和文件摘要见 [independent-review.md](independent-review.md)。版本级独立复审已通过。验收范围限于固定源码、既有测试源码和离线回放。
