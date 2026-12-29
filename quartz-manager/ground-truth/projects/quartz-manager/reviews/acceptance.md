# 验收记录 · Quartz Manager

结论为源码内部复核和合成响应离线检查通过。保留[运行时待核验事项](../assembled-behaviors/pending.yaml)，尚无独立人工审定。统计范围见[汇总](../assembled-behaviors/assembly-summary.md)。

## 复现

从 quartz-manager 仓库根目录运行[检查器](../tools/check.py)。使用 Python 3.10 以上版本与 PyYAML，保留断言，勿启用 -O。本次环境为 Python 3.13.9 与 PyYAML 6.0.3。需要含恢复模块和辅助输入的[工作树](../source-manifest.yaml)。

```sh
python3 -B ground-truth/projects/quartz-manager/tools/check.py
```

| 检查 | 结果 |
|---|---|
| 基线与入口 | 151 个后端文件，2 个目录链接，14 个处理方法和 2 个过滤器入口。11 个核心操作均有正向路径。 |
| 输入子集 | 7 项约束示例符合预期，包含重复参数配对、间隔和日期边界。 |
| 离线场景 | 75 条符合预期，含 20 条正向。7 个多调用目标下有 45 条路径实际到达至少两个模拟请求。 |
| 模型变异 | 13 项内存改动均被拒绝。覆盖凭据来源、命令路径、状态判定、重排与读回、调用轨迹和失败终止等。 |

合成响应与预期请求用于检查流程内部的一致性。预期轨迹中的 flowRefs 用于回归比对，不能提供独立运行证据。当前环境无可用 Java 运行时、Maven 与 Docker，未执行 Java 测试、真实 HTTP 请求或 Quartz 后台任务，亦未验证消息送达。安全过滤器、序列化及依赖解析需要在实际部署上复核。

## 交付文件 SHA-256

以下路径相对于本项目 GT 目录，排除本记录自身。清单供独立比对，未纳入上述命令。

```text
35625f1b8becfddd1b142ce62ebc400f7d1c9ab7125a6a09f8c72e56fdda3e18 assembled-behaviors/assembly-summary.md
b9dfbe095f311e443a25ed53f9c9d4b7a25fc1db155b39e029ae00c1c2e63ba5 assembled-behaviors/behaviors.yaml
1de8c18fa57a3f3e537726d4ea781314a2496bf1fc5ab669164af8cbed3469f4 assembled-behaviors/evidence.yaml
07e1bcce873245e8c4c4c988d6a788814dfba6cb9873f91f26a2763405de54cf assembled-behaviors/fixtures.yaml
ba838790d1cca88bd3335ae9e1cd0a14059933c41628ac2e9863312e21533b26 assembled-behaviors/operation-mapping.yaml
d3a6a88ac5bf0a6b946c1c47136e7594844dab54e2ed39e952effcb3b5399d25 assembled-behaviors/pending.yaml
39b70cae81eb96063a21968b88e8d7580e01c18002b868ff3f2f6a047b8ee7d4 behavior-candidates.yaml
776cf8026c621ad935973ccd679e11b58032e04e73c33043824983ba606d3614 dsl-contract.md
2799bfba72549f3d9b38e7e2e4bb5dd64731d0412b945da5ba1d95ed51eabc50 endpoint-facts/continuations/fire.yaml
d5ea8236120094a6ccdd49c9f69f0880dd9fb7dfbcbcbc336110a49255c2cb0d endpoint-facts/definitions/op.http.create.yaml
37ac35d6dd00d1b9cbba103ff4bcdda129bf5d3469442f7f798d49c0d355b68a endpoint-facts/definitions/op.http.detail.yaml
9f6609bccb59df0b36de0d60e46f623ce11a8e26429cf4dc41071b45e7b91361 endpoint-facts/definitions/op.http.health.yaml
737b29c1e63e62e1ace8cdaa6b19e92c6a676a2e3a19608c081dd4317b9ee520 endpoint-facts/definitions/op.http.invalidate.yaml
e5f053e619088261da415e7c9cc7eb48d8b5455253ec158957431dfe24befd2a endpoint-facts/definitions/op.http.jobs.yaml
d18a9ac4b58c068fc1b7c896b7ccef8a07403a2db4d2f3c5fd494f4cabcf43e2 endpoint-facts/definitions/op.http.login.yaml
b1b93b796745f2386c0cc3dc70d8cf9f601f24de6ddb49208d233b099da16a90 endpoint-facts/definitions/op.http.logout.yaml
d773cf3d158dcee1d1fbb54e5074cb2cb60f053b5353762d333880bb10ef55cc endpoint-facts/definitions/op.http.pause.yaml
be234770223b8a0f0bc84bd371ebbae8ac0b5b04b7f052c79df5a1c5e0e0db30 endpoint-facts/definitions/op.http.refresh.yaml
89935872fbbae5b4fa5eff98f20a7bd6dabcb65a9b5b67000869fbef469b2761 endpoint-facts/definitions/op.http.resume.yaml
53d0f76dc83cecb79809860078bb8526317118a5a0ed7973f83f20a20a104773 endpoint-facts/definitions/op.http.run.yaml
2c71417eea45caf1c92cb511599f46d1291b5f27d020d63dd25318298bb53f08 endpoint-facts/definitions/op.http.scheduler.yaml
557840672588d8edee627fa33d6145c33699d21d59bb0f9095c69c612fd29ad2 endpoint-facts/definitions/op.http.stop.yaml
f3dab98d9af8da40545e551a0c3713c08017b4633761dd9985b0ad91d7978ee6 endpoint-facts/definitions/op.http.triggers.yaml
a60b3028d596698fe490777ac6db4cefd099144ae2ad683a05eaa399f171845d endpoint-facts/definitions/op.http.update.yaml
8a9595ec98aa591d889be4d1c879d3a301cf5d62d445893d2652ba74a8832b29 endpoint-facts/definitions/op.http.who.yaml
76e1f0f54685026279d301550bb907f346e02726de1511f32798f56325d6506d endpoint-facts/index.yaml
12fa4671ba080ddbb8763555351b335ee086e409313686bcd50c3ccc02c6a153 reviews/behavior-review.md
df90e0bc29e69e68b1a86d15feb5e0b3f9abdad4c0a998cca1f29f293e5ee220 reviews/endpoint-review.md
783c6556ca41b35a1636c7c633b05d40a1d591f04ba93be9a16ebea36be34784 source-manifest.yaml
ef8835e6ba88f921a0ffb1ed01e32ba16d21ee6c49245cadded31e2fca0265a4 tools/check.py
570efb92039f14bc784fd205a638dd9afd80d2746c475cedc3322d54e0a5c20d views/activities/core.md
```
