# Spring Batch REST · 内部验收

**状态为 INTERNAL_SOURCE_AND_OFFLINE_VERIFICATION。** 适用基线为 Core 示例，源码树 SHA-256 为 `2fc0cf5619736cbf9462312f5824ea401d3f6d0a17e2a3093135778d4b82689a`。未进行外部独立审定。此快照可用于复核模型和设计测试。

| 检查项 | 结果 |
|---|---|
| 源码快照 | 84 个文件、2 个目录链接，源文件和辅助证据哈希一致 |
| 入口 | 5 个 Core 操作与 OpenAPI 对齐，2 个扩展操作另记 |
| 目标 | 5 个多调用，4 个单调用 |
| 离线路径 | 55 个通过，其中正向 15、守卫 4、反例 36 |
| 多调用模型 | 45 条路径中 26 条实际到达至少两个 CALL，含 9 条正向。其余路径按预期提前停止 |
| 内存变异 | 9 项全部被拒绝 |
| 实际服务 | 未启动。当前环境无可用 Java 运行时、Maven 或 Docker，未运行原生集成测试、数据库和异步任务 |
| 外部独立复审 | 未执行。应由独立审查者确认条件性目标能否纳入正式实验 |

## 复跑

在 spring-batch-rest 目录，使用安装了 PyYAML 的 Python 3 执行下列命令。保持断言开启，无需写入项目文件。

```sh
python3 -B ground-truth/projects/spring-batch-rest/tools/check.py
```

检查器核对源码与证据范围、当前项目所用 Controller 注解、引用、分支、请求值、跳过的调用、保留的直接响应执行 ID 和终点。变异涵盖执行主键和实例主键互换、错误路由、调用历史丢失、取消异步轮询、历史条件常量替换、绕过注册选择、第二批参数错误和错误后继续。两个不同目标各检查一次主键误用。校验针对已声明的模型子集和已列路径，不能证明所有运行环境下的行为。

## 复核快照

下列摘要只标识本次经内部校验的文件，不包含本记录本身。修改任一模型后请重新校验和审查。

```text
148d3908799d2d09dd421bea3c43511c4d47a3011dc8f049638ba3c86c8cc2c1 assembled-behaviors/assembly-summary.md
88238d96107f4ae28fd523d9edf152213719091fcbd57f08238d440ef03e5775 assembled-behaviors/behaviors.yaml
c595e590a6574f10d15bd8ae68f24a6adcebf26ec3f745455c78980c7c3f82b3 assembled-behaviors/evidence.yaml
30e61767bd1ab215ab8b0338cfd54c9db4866eb42cba43a142a8a55ed3255007 assembled-behaviors/fixtures.yaml
4ad37b17ade545f128635d8e6b6bf83fedc8f88372021c397edb214c06184ce4 assembled-behaviors/operation-mapping.yaml
05850d05fbfdbb20d67ab8124fb7bac8a3c27768f6b6f363958b2ca94c0b16c4 assembled-behaviors/pending.yaml
e49d11ceaea85a4edbc338b5e435abefcd0fdd28e3ad432c37a21f753c438e8f behavior-candidates.yaml
a785c2180cc2ed63c2cf134f31a833e02036b4dacf60dccbb7fd5164fa103dbb dsl-contract.md
6cd8ba6ff70be4c8fcf2f827f310fe55442bd897d92da39503a94c793143e20a endpoint-facts/definitions/op.http.execGet.yaml
32e23ed524a63d187a0d5288d3da781cbe427a86b260f920ffff5c43b9a4e671 endpoint-facts/definitions/op.http.execList.yaml
42b9a6d90f3744766ce62e1123c38e7ddb076037a6e95b8162123dbe56dfa62a endpoint-facts/definitions/op.http.jobGet.yaml
535ed59b9c6f97067bb4167e6b791e0b4edae71a1f18d26f9377057fedf4620e endpoint-facts/definitions/op.http.jobList.yaml
3eb7b755778720f283789431b532b3820ff752947954d5354e9f5efa8c6cab7f endpoint-facts/definitions/op.http.launch.yaml
11d216c600d718e92ecac2de242c6d6ebcf86a482ff118c1645e8e4fef320457 endpoint-facts/definitions/op.http.quartzGet.yaml
83ffa16a01060911a5d27d957d3b4b0eec1fd5dee2532cffa3e4fe35cb091c1e endpoint-facts/definitions/op.http.quartzList.yaml
76861909ad2b182672fe45df1f054fc75b1e7a8ae35e76db24f2fa8310049691 endpoint-facts/index.yaml
13ed6fc6c7b6fcbb1bb3711e83bfb47f135b43153c9fe162d9549cfe186b0e61 reviews/behavior-review.md
4b1110c0acf4ea22738b6b66f5a90dc85962b53a4175bb01e1df2bc8f611a447 reviews/endpoint-review.md
ddae667c1092c61bb970b497a72a33ff0c60bdd3dd95d1d28fb5c4f38967fe13 source-manifest.yaml
be763d5276cf7d23e8d41c672229c3525bb290229e92b04759601b78cc444981 tools/check.py
15ad61419c37933d253f78f100848166c64cc3cee51153125bda778329366d1a views/activities/core.md
```
