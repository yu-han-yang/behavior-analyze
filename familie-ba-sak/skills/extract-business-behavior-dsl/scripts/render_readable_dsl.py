#!/usr/bin/env python3
"""Render state-chain readable DSL as concise Markdown and Mermaid."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from compile_readable_dsl import STEP_KINDS, read_bundle, require_list, require_map


def text(value: Any) -> str:
    return str(value) if value is not None else ""


def mermaid_text(value: Any) -> str:
    return text(value).replace('"', "'").replace("\n", " ")


def semantic_step(raw_step: Any) -> tuple[str, dict[str, Any], str | None]:
    step = require_map(raw_step, "step")
    keys = [key for key in STEP_KINDS if key in step]
    if len(keys) != 1:
        raise ValueError(f"step must have exactly one semantic key, got {keys}")
    kind = keys[0]
    raw_payload = step[kind]
    payload = raw_payload if isinstance(raw_payload, dict) else {"value": raw_payload}
    return kind, payload, step.get("id")


def describe_step(raw_step: Any) -> str:
    kind, payload, _ = semantic_step(raw_step)
    if kind == "transition":
        aggregate = payload.get("aggregate", "Aggregate")
        return f"{aggregate}: {payload.get('from', '?')} → {payload.get('to', '?')}"
    if kind == "observe":
        return f"读取 {payload.get('operation') or payload.get('value')}"
    if kind == "invoke":
        return f"调用 {payload.get('operation') or payload.get('value')}"
    if kind == "require":
        return f"校验 {payload.get('condition') or payload.get('value')}"
    if kind == "action":
        return text(payload.get("description") or payload.get("value"))
    if kind == "publish":
        return f"发布 {payload.get('event') or payload.get('operation') or payload.get('value')}"
    if kind == "consume":
        return f"消费 {payload.get('operation') or payload.get('value')}"
    if kind == "createTask":
        return f"创建任务 {payload.get('operation') or payload.get('value')}"
    if kind == "wait":
        return f"等待 {payload.get('condition') or payload.get('value')}"
    if kind == "applyRule":
        return f"应用规则 {payload.get('rule') or payload.get('value')}"
    if kind == "humanTask":
        return f"人工任务 {payload.get('task') or payload.get('value')}"
    if kind == "callBehavior":
        return f"调用行为 {payload.get('behavior') or payload.get('value')}"
    if kind == "compensate":
        return f"补偿步骤 {payload.get('forStep')}"
    if kind == "return":
        return f"返回 {payload.get('outcome') or payload.get('value')}"
    return kind


def outcome_map(behavior: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for raw in require_list(behavior.get("outcomes", []), "outcomes"):
        outcome = require_map(raw, "outcome")
        for path in require_list(outcome.get("paths", []), "outcome.paths"):
            result[str(path)] = outcome
    return result


def render_chain(lines: list[str], chain: list[Any], heading: str) -> None:
    lines.append(f"#### {heading}")
    lines.append("")
    for index, step in enumerate(chain, start=1):
        lines.append(f"{index}. {describe_step(step)}")
    lines.append("")


def render_mermaid(behavior: dict[str, Any]) -> list[str]:
    lines = ["```mermaid", "flowchart LR"]
    initial = require_map(behavior.get("initialState", {}), "initialState")
    initial_label = "<br/>".join(f"{key}={value}" for key, value in initial.items()) or "Initial state"
    lines.append(f'  S["{mermaid_text(initial_label)}"]')
    outcomes = outcome_map(behavior)

    paths: list[tuple[str, list[Any], str]] = [("main", require_list(behavior.get("chain", []), "chain"), "main")]
    for raw_alt in require_list(behavior.get("alternatives", []), "alternatives"):
        alt = require_map(raw_alt, "alternative")
        paths.append((str(alt["id"]), require_list(alt.get("chain", []), "alternative.chain"), text(alt.get("when") or alt.get("name") or alt["id"])))

    for path_index, (path_id, chain, path_label) in enumerate(paths):
        prefix = f"P{path_index}"
        previous = "S"
        for step_index, raw_step in enumerate(chain):
            node_id = f"{prefix}_{step_index}"
            label = describe_step(raw_step)
            lines.append(f'  {node_id}["{mermaid_text(label)}"]')
            connector = f' -->|"{mermaid_text(path_label)}"| ' if step_index == 0 and path_index > 0 else " --> "
            lines.append(f"  {previous}{connector}{node_id}")
            previous = node_id
        outcome = outcomes.get(path_id)
        if outcome:
            outcome_id = re.sub(r"[^A-Za-z0-9_]", "_", f"O_{path_index}_{outcome.get('id')}")
            outcome_label = f"{outcome.get('kind')}: {outcome.get('result')}"
            lines.append(f'  {outcome_id}(["{mermaid_text(outcome_label)}"])')
            lines.append(f"  {previous} --> {outcome_id}")
    lines.append("```")
    return lines


def render_behavior(raw: dict[str, Any]) -> str:
    behavior = require_map(raw.get("behavior", raw), "behavior")
    lines: list[str] = [f"## {behavior['id']} {behavior['name']}", ""]
    lines.extend([f"目标：{behavior['goal']}", "", f"触发：`{behavior['trigger']}`", ""])

    services = ", ".join(f"`{item}`" for item in behavior.get("services", []))
    aggregates = ", ".join(f"`{item}`" for item in behavior.get("aggregates", []))
    lines.extend([f"涉及服务：{services or '无'}", "", f"状态范围：{aggregates or '无'}", ""])

    initial = require_map(behavior.get("initialState", {}), "initialState")
    lines.extend(["### 初始状态", ""])
    for aggregate, state in initial.items():
        lines.append(f"- `{aggregate} = {state}`")
    lines.append("")

    render_chain(lines, require_list(behavior.get("chain", []), "chain"), "主状态转移链")
    for raw_alt in require_list(behavior.get("alternatives", []), "alternatives"):
        alt = require_map(raw_alt, "alternative")
        title = alt.get("name") or alt["id"]
        render_chain(lines, require_list(alt.get("chain", []), "alternative.chain"), f"备选路径：{title}")
        if alt.get("when"):
            lines.insert(len(lines) - 1, f"触发条件：{alt['when']}")

    lines.extend(["### 状态转移图", "", *render_mermaid(behavior), "", "### 结果", ""])
    lines.append("| 类型 | 路径 | 最终状态 | 业务结果 |")
    lines.append("|---|---|---|---|")
    for raw_outcome in require_list(behavior.get("outcomes", []), "outcomes"):
        outcome = require_map(raw_outcome, "outcome")
        paths = ", ".join(text(item) for item in outcome.get("paths", []))
        final_state = "; ".join(f"{key}={value}" for key, value in require_map(outcome.get("finalState", {}), "finalState").items())
        lines.append(f"| {outcome.get('kind')} | {paths} | {final_state} | {outcome.get('result')} |")
    lines.append("")

    evidence = ", ".join(f"`{item}`" for item in behavior.get("evidence", []))
    lines.extend([f"证据：{evidence or '未声明'}", ""])
    return "\n".join(lines)


def render_bundle(path: Path) -> str:
    root, behaviors, _, _, _ = read_bundle(path)
    model = require_map(root.get("model"), "model")
    lines = [f"# {model.get('name', model.get('id'))} 业务行为", "", "本报告只展示以状态迁移为核心的 BusinessBehavior；纯读取能力保留在 Operation 清单中。", ""]
    lines.extend(["## 行为目录", "", "| ID | 名称 | 目标 |", "|---|---|---|"])
    for raw in behaviors:
        behavior = require_map(raw.get("behavior", raw), "behavior")
        lines.append(f"| {behavior['id']} | {behavior['name']} | {behavior['goal']} |")
    lines.append("")
    for raw in behaviors:
        lines.append(render_behavior(raw))
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render readable Business Behavior DSL as Markdown and Mermaid.")
    parser.add_argument("input", type=Path, help="Readable YAML file or bundle directory")
    parser.add_argument("--output", default="-", help="Output Markdown path or '-' for stdout")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        rendered = render_bundle(args.input)
        if args.output == "-":
            sys.stdout.write(rendered)
        else:
            Path(args.output).write_text(rendered, encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
