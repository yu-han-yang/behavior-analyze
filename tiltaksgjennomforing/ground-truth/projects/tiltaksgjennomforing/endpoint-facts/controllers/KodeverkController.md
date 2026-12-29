# KodeverkController Endpoint Source Fact Cards

## GET /kodeverk

### 1. 基本信息

- Endpoint ID：`kodeverk-controller-get`
- Handler：`KodeverkController.get`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/kodeverk/KodeverkController.java:23-29`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

一次返回前端所需的两组静态代码表：全部措施类型及全部协议展示状态。结果来自当前进程加载的 Java 枚举，不读取数据库。

### 3. 输入与前置检查

- 无路径、查询、Header、Cookie 或请求体参数。
- Controller 标注 `@Unprotected`，源码未要求认证主体、角色或业务权限。
- 无业务 guard。

### 4. 公共执行链

`KodeverkController.get` → 本类 `tiltakstyper()` → 遍历 `Tiltakstype.values()` → 本类 `statuser()` → 遍历 `Status.values()` → 组装 Map 返回。

### 5. 分支与流程

```yaml
branch: 返回完整代码表
flow:
  - step: 1
    action: 遍历全部 Tiltakstype 枚举并生成名称、说明、处理主题字段
    reads:
      - Tiltakstype.values()
    when:
      - 当前措施类型定义了 tiltakskodeArena 时，在该项中附加 tiltakskodeArena
  - step: 2
    action: 遍历全部 Status 枚举并生成名称和说明字段
    reads:
      - Status.values()
  - step: 3
    action: 以 tiltakstyper 和 statuser 为键返回两组列表
outcome: SUCCESS
```

`tiltakskodeArena` 仅对该字段非 null 的措施项出现；这是单项返回结构差异，不产生状态或外部效果。

### 6. 状态与数据影响汇总

只创建响应所需的内存 Map/List；无持久化、缓存写入、远端影响或异步影响。

### 7. 跨服务与异步关系

无跨服务调用、消息发布、事件、线程或后台任务。

### 8. 失败与部分成功

源码中没有显式异常处理或事务。枚举遍历和内存组装若抛出运行时异常，请求整体失败；没有可保留的部分业务效果。

### 9. 组装 Behavior 时需要人工决定的事项

- 是否把聚合接口与两个细分代码表接口视为同一人工业务边界。
- 枚举新增值会自动进入响应；源码没有版本协商机制。

### 10. 证据范围与置信度

已追踪 Controller、`Status` 与 `Tiltakstype` 枚举至最终返回。未发现外部依赖或隐藏写入；置信度高。

## GET /kodeverk/statuser

### 1. 基本信息

- Endpoint ID：`kodeverk-controller-statuser`
- Handler：`KodeverkController.statuser`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/kodeverk/KodeverkController.java:31-39`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

返回全部协议展示状态，每项包含枚举名 `navn` 和面向用户的挪威语说明 `beskrivelse`。

### 3. 输入与前置检查

- 无请求参数或请求体。
- `@Unprotected`，源码未要求认证或权限。
- 无业务 guard。

### 4. 公共执行链

`KodeverkController.statuser` → `Status.values()` → Stream 映射为 Map → List 返回。

### 5. 分支与流程

```yaml
branch: 返回状态代码表
flow:
  - step: 1
    action: 按枚举声明顺序读取全部 Status 值
    reads:
      - ANNULLERT
      - AVBRUTT
      - PÅBEGYNT
      - MANGLER_GODKJENNING
      - KLAR_FOR_OPPSTART
      - GJENNOMFØRES
      - AVSLUTTET
  - step: 2
    action: 将每个值映射为 navn 和 beskrivelse
  - step: 3
    action: 返回映射后的列表
outcome: SUCCESS
```

### 6. 状态与数据影响汇总

仅产生响应内存对象；无本地持久化、外部或异步影响。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

无显式异常、事务或逐项副作用；运行时异常会使整体请求失败，不存在部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 该技术代码表是否需要纳入后续人工选择的业务边界。

### 10. 证据范围与置信度

已追踪到 `Status` 枚举定义和最终返回，置信度高。

## GET /kodeverk/tiltakstyper

### 1. 基本信息

- Endpoint ID：`kodeverk-controller-tiltakstyper`
- Handler：`KodeverkController.tiltakstyper`
- 源码入口：`src/main/java/no/nav/tag/tiltaksgjennomforing/kodeverk/KodeverkController.java:41-53`
- 类型：`TECHNICAL`
- 分析状态：`SOURCE_TRACED`

### 2. 实际作用

返回系统支持的全部措施类型，每项包含枚举名、说明和处理主题；只有配置了 Arena 措施码的类型才额外返回该代码。

### 3. 输入与前置检查

- 无请求参数或请求体。
- `@Unprotected`，源码未要求认证或权限。
- 无业务 guard。

### 4. 公共执行链

`KodeverkController.tiltakstyper` → `Tiltakstype.values()` → Stream 映射为 Map → List 返回。

### 5. 分支与流程

```yaml
branch: 措施类型有 Arena 代码
when:
  - Tiltakstype.tiltakskodeArena 非 null
flow:
  - step: 1
    action: 读取措施类型的枚举名、说明、处理主题和 Arena 代码
  - step: 2
    action: 返回包含 navn、beskrivelse、behandlingstema、tiltakskodeArena 的项目
outcome: SUCCESS
---
branch: 措施类型无 Arena 代码
when:
  - Tiltakstype.tiltakskodeArena 为 null
flow:
  - step: 1
    action: 读取措施类型的枚举名、说明和处理主题
  - step: 2
    action: 返回不含 tiltakskodeArena 的项目
outcome: SUCCESS
```

当前源码中 `SOMMERJOBB` 属于第二分支，其余五种措施类型属于第一分支。

### 6. 状态与数据影响汇总

仅产生响应内存对象；无本地持久化、外部或异步影响。

### 7. 跨服务与异步关系

无。

### 8. 失败与部分成功

无显式异常、事务或逐项副作用；运行时异常会使整体请求失败，不存在部分成功。

### 9. 组装 Behavior 时需要人工决定的事项

- 下游是否依赖字段缺失来区分“没有 Arena 代码”，而不是显式 null。
- 该技术代码表是否属于后续人工选择的业务边界。

### 10. 证据范围与置信度

已追踪到 `Tiltakstype` 枚举定义和最终返回，置信度高。
