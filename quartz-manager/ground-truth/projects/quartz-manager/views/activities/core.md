# Quartz Manager 管理活动图

图中操作名对应[端点索引](../../endpoint-facts/index.yaml)里的 op.http 后缀。各入口是独立目标，每次从已声明的隔离条件开始。图只展开主要路径，完整失败分支、断言与跳过的调用见[行为定义](../../assembled-behaviors/behaviors.yaml)。每次调用都先核对响应，失败或无法判读即终止并保留已发请求。

## 登录并验证访问

```mermaid
flowchart LR
  A["POST login 表单"] --> B["取得本次 accessToken"]
  B --> C["以 Bearer 头 GET scheduler"]
  C --> D["核对目标实例的快照"]
```

其余目标直接使用夹具提供的授权头。

## 首启、维护和关闭

```mermaid
flowchart TD
  A["GET scheduler 核对同一调度器"] --> B{"目标与初始条件"}
  B -->|"首次启动 · 新实例 STOPPED 且键为数组"| C["GET run"]
  C --> D["GET scheduler 确认 RUNNING"]
  B -->|"维护 · RUNNING"| E["GET pause"]
  E --> F{"GET scheduler 确认 PAUSED"}
  F -->|"未确认"| G["终止，不发送恢复请求"]
  F -->|"已确认 · 选 resume"| H["GET resume"]
  F -->|"已确认 · 选 run"| I["GET run"]
  H --> D
  I --> D
  B -->|"关闭 · RUNNING 或 PAUSED"| J["GET stop"]
  J --> K["GET scheduler 确认 STOPPED 且 triggerKeys 为 null"]
```

控制调用要求 204 空体。所有快照须匹配 name 和 instanceId。关闭路径只用于可销毁实例，终点后没有启动边。

## 新建与重排

```mermaid
flowchart TD
  A{"新建时如何确定类名"} -->|"查目录"| B["GET jobs"]
  B --> C{"目标类是否唯一"}
  C -->|"否"| D["停止，未创建"]
  C -->|"是"| E["POST 简单触发器"]
  A -->|"已知可用类"| E
  E --> F["GET 详情核对新键、作业和计划"]
  G{"重排前是否需要准备对象"} -->|"是"| H["POST 初始计划"]
  G -->|"否"| I["GET 现有详情"]
  H --> I
  I --> J["核对原计划与作业归属"]
  J --> K["PUT 新重复计划"]
  K --> L["GET 核对原 JobKey 和新计划"]
```

两条写入路径都使用尚未运行的调度器，依靠独立读回确认计划。准备对象的 POST 成功后才使用其返回的作业键。重排时请求仍带 jobClass，目标保留原有作业。

## 从清单查详情

```mermaid
flowchart LR
  A["GET triggers 跨组清单"] --> B{"DEFAULT 下目标名称唯一"}
  B -->|"否"| C["停止，未请求详情"]
  B -->|"是"| D["按所选名称 GET 简单触发器"]
  D --> E["核对键、作业归属和计划"]
```

夹具事先确认目标类型。清单只给出键。已知名称直接查详情归入 snapshot，单独查看状态、类目录与触发器清单分别归入 status、catalog 和 inventory。
