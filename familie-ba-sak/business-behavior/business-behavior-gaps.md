# DSL 剖面覆盖与剩余缺口

## 剖面覆盖

| 剖面 | 状态 | 结论 |
|---|---|---|
| security | ENABLED | 角色、案件访问和双人职责分离影响操作结果。 |
| contract-evolution | UNKNOWN | 缺少权威线契约版本与兼容策略。 |
| consistency | ENABLED | 已表达本地事务、跨服务非原子效果和支付幂等。 |
| saga | UNKNOWN | 有持久任务编排，但无显式 saga 身份或补偿策略。 |
| temporal | ENABLED | 已表达暂停期限、定时恢复和任务退避。 |
| messaging | ENABLED | 已表达持久任务通道和决定 V2 Kafka 通道。 |
| resilience | ENABLED | 已表达重试、退避和来文恢复。 |
| deployment | UNKNOWN | src 中没有可验证的运行拓扑。 |
| configuration | ENABLED | 已表达费率开关与定时配置。 |
| human-workflow | ENABLED | 已表达处理任务、审批任务与职责分离。 |
| data-governance | UNKNOWN | 缺少数据分类、目的和保留政策。 |
| observability | ENABLED | 已表达业务指标与访问审计。 |
| test-coverage | ENABLED | 已表达关键测试、夹具和覆盖声明。 |
| rules | ENABLED | 已表达案件持续性、费率兼容和提交完整性规则。 |
| behavior-composition | NOT_APPLICABLE | 源码没有显式 BusinessBehavior 复用单元。 |
| batch | ENABLED | 已表达对账数据块、检查点和聚合完成。 |
| errors | ENABLED | 已表达功能错误、人工跟进、延迟和恢复映射。 |
| projections | ENABLED | 已表达扩展处理与案件查询视图。 |
| evolution | UNKNOWN | 仅分析 src，缺少先前模型修订与 ID 迁移。 |
| quality | UNKNOWN | src 中没有可验证的非功能目标阈值。 |
| custom-entrypoints | NOT_APPLICABLE | 已识别入口均属于标准入口类型。 |

## 延后建模的源码事实

### gap.secondary-entrypoint-inventory：次级入口目录

- 类别：`secondary-entrypoints`
- 已观察事实：src 中还存在未逐项录入的辅助控制器、事件入口、任务处理器和计划任务。
- 原因：本次模型聚焦改变核心聚合生命周期的入口。
- 影响：生成文档不能作为服务全部端点与任务类型的穷尽清单。
- 下一步：按控制器、`TaskStepBeskrivelse`、`Scheduled` 和消费者注解生成完整操作目录，再筛选新增状态链。
- 优先级：MEDIUM

### gap.secondary-domain-behaviors：次级领域行为

- 类别：`secondary-domain-chains`
- 已观察事实：资格期间、EØS 计算、出生事件、追偿和多种文档操作包含业务变更，但未在 12 条主链中逐项展开。
- 原因：本次按核心案件生命周期、决定执行及来文、对账、费率变更三个独立流程划定可读主模型。
- 影响：针对这些次级域生成测试时仍需回到 src 补提聚合、迁移和失败结果。
- 下一步：按次级域分别增加聚合目录和行为文件，并复用当前证据与剖面 ID。
- 优先级：HIGH

## 非标准语义

未发现需要自定义 DSL 扩展才能表达的项目特有语义。

## 因证据缺失而未知

- 持久任务在崩溃与重放下的实际交付保证未知；需要 processering 运行库或等价集成测试。
- 人员标识、来文和安全日志的数据分类、保留期限与允许目的未知；需要 src 内权威政策或清理实现。
- 环境实例、区域、数据库、Kafka 和外部路由拓扑未知；需要 src 内部署描述符或运行时清单。
- 线契约版本、消费者兼容窗口和稳定模型 ID 的历史演进未知。

## 预期但未实现

没有从当前请求或 src 内契约发现“明确要求但实现缺失”的能力。
