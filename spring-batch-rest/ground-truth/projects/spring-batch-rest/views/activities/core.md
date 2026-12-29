# Core 多调用行为活动图

以 [模型的 flow](../../assembled-behaviors/behaviors.yaml) 为准。图中省略各次 HTTP 调用共有的三路分流。成功获取所需资源才继续，明确失败沿已执行前缀传播，无响应或输出不可信则停在 UNKNOWN。

## discover · 从目录启动

```mermaid
flowchart LR
 A["GET /jobs"] --> B{"唯一匹配 personJob？"}
 B -->|否| C["禁止提交"]
 B -->|是| D["POST /jobExecutions<br/>使用选中名称"]
 D --> E{"同名且同步完成？"}
 E -->|是| F["成功"]
 E -->|否| G["断言失败"]
```

## track · 追踪同一执行

```mermaid
flowchart TD
 A["POST /jobExecutions"] --> B{"名称一致且快照可追踪？"}
 B -->|否| C["停止，禁止猜测执行 ID"]
 B -->|是| D["GET /jobExecutions/{id}<br/>使用 POST 返回的 id"]
 D --> E{"执行、实例、作业均匹配？"}
 E -->|否| F["身份断言失败"]
 E -->|是| G{"核对 status 和 exitCode"}
 G -->|均完成| H["成功"]
 G -->|均失败| I["业务失败"]
 G -->|执行中| J{"异步且尚有查询预算？"}
 J -->|是| K["等待 250 ms"]
 K --> D
 J -->|否| L["终态未知"]
 G -->|其他| L
```

## history · 核对历史可见性

```mermaid
flowchart LR
 A["同步 POST"] --> B{"同名且完成？"}
 B -->|否| C["停止"]
 B -->|是| D["GET /jobExecutions<br/>绑定响应名称及退出码"]
 D --> E{"符合窗口且唯一命中本次执行？"}
 E -->|是| F["历史可见"]
 E -->|否| G["窗口断言失败，保留启动记录"]
```

## inspect · 下钻失败详情

```mermaid
flowchart LR
 A["按 FAILED 查询，limitPerJob=1"] --> B{"唯一且与预置最新项一致？"}
 B -->|否| C["停止"]
 B -->|是| D["按记录的执行 id 查详情"]
 D --> E{"身份一致且仍为 FAILED？"}
 E -->|是| F["定位成功，作业失败"]
 E -->|否| G["断言失败"]
```

## contrast · 两批参数隔离

```mermaid
flowchart TD
 A{"初始 writer 为空？"} -->|是| B["提交 D 组，大写"]
 A -->|否| C["禁止启动"]
 B --> D{"同步完成且只有两条 DOE？"}
 D -->|否| E["禁止第二批"]
 D -->|是| F["提交 To 组，小写"]
 F --> G{"同步完成且执行 ID 不同？"}
 G -->|是| H{"原前缀保留且追加三条 toe？"}
 G -->|否| I["断言失败"]
 H -->|是| J["两批隔离"]
 H -->|否| I
```

writer 读取失败时停止于未知，任何一个检查都不清空业务结果。
