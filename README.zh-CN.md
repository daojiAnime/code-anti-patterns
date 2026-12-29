# code-anti-patterns

[![Release](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml/badge.svg?branch=master)](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/daojiAnime/code-anti-patterns)](https://skills.sh/daojiAnime/code-anti-patterns)

[English](README.md) | 简体中文

**单一入口、渐进式披露（L1 / L2 / L3）的代码与 Vibe Coding 反模式审计 Skill**，覆盖 Python、Rust、TypeScript、React 以及测试膨胀、删除优先、证据门禁、上下文感知安全与机械双向棘轮。

项目内置 **22 个通过 SHA-256 校验的规则包**（17 个来自上游权威规范编译 + 5 个补盲型深度审查包）与 **零依赖 AST 扫描脚本**，按任务需要逐层加载，避免把大段清单塞满上下文。

---

## 通过 `npx skills` 安装

需要 Node.js >= 22.20，兼容 Claude Code、Codex、Cursor、Antigravity、OpenCode 等支持 Agent Skills 规范的工具。

```bash
# 安装到当前项目
npx skills add daojiAnime/code-anti-patterns

# 全局安装（所有项目可用）
npx skills add -g daojiAnime/code-anti-patterns

# 指定目标 Agent 并以复制模式非交互安装
npx skills add daojiAnime/code-anti-patterns --skill code-anti-patterns -a claude-code -a codex -y --copy

# 不安装直接单次运行
npx skills use daojiAnime/code-anti-patterns@code-anti-patterns

# 检查更新与升级
npx skills check
npx skills update code-anti-patterns
```

也可以在项目的 `package.json` 中声明以便团队同步：

```json
{
  "skills": ["daojiAnime/code-anti-patterns@code-anti-patterns"]
}
```

```bash
npx skills sync -y
```

---

## 渐进式三层架构（L1 / L2 / L3）

```text
审查请求 / git diff
  │
  ├─► L1（默认必走）   通用 AI 坏味道 + 仅加载匹配后缀的语言包
  │                    （.py / .rs / .ts / .tsx / .jsx）+ 可选 diff 雷达
  │
  ├─► L2（按分支加载） 仅在任务命中对应盲区时按需读取：
  │                    • 测试膨胀与假验证（含协议黄金样本豁免）
  │                    • 删除优先与四步收缩（含隐式入口与保护区）
  │                    • 证据驱动 Input-Trace 合并门禁
  │                    • 上下文感知安全（Profile A 业务服务 / Profile B 协议逆向）
  │
  └─► L3（重复问题固化）零依赖 AST 扫描 + 按文件双向棘轮
                       （scripts/scan_blindspots.py）接入 CI / pre-commit
```

### 核心边界与优先级

1. **仓库规范优先**：目标仓库的 `CODING_STANDARDS.md`、`AGENTS.md` 和 linter 配置高于通用社区规则。
2. **保护档案与逆向资产**：默认跳过永久知识库、ADR、已应用迁移文件以及逆向字典/反编译转储/抓包样本；删除任何公开符号前必须核验 5 类隐式入口。
3. **保护关键测试**：协议/字节级黄金向量、单次写幂等与 `OUTCOME_UNKNOWN` 矩阵、会话生命周期退场矩阵、高并发压测严禁盲目去重合并。
4. **强制反例证据链**：`Blocker` / `Major` 门禁结论必须给出具体触发输入、`file:line` 传播路径与被破坏的不变量，拒绝“看起来有风险”的空泛警告。

---

## 规则包目录（共 22 个）

- **通用核心（3，编译）**：`anti-defensive.md`、`karpathy-llm-pitfalls.md`、`code-simplification.md`
- **Python（4，编译）**：`ruff-anti-patterns.md`、`google-python-style.md`、`dignified-python.md`、`architecture-and-dataclasses.md`
- **Rust（3，编译）**：`clippy-anti-patterns.md`、`microsoft-pragmatic-rust.md`、`rust-design-anti-patterns.md`
- **TypeScript（3，编译）**：`typescript-eslint-strict.md`、`google-ts-style.md`、`ts-anti-slop-rules.md`
- **React（4，编译）**：`react-no-unnecessary-effects.md`、`react-purity-rules.md`、`eslint-react-rules.md`、`posthog-and-vercel-react.md`
- **补盲深度包（5，自撰）**：
  - `references/blindspots/test-and-verification-bloat.md`
  - `references/blindspots/deletion-and-dead-weight.md`
  - `references/blindspots/evidence-trace-gate.md`
  - `references/blindspots/context-aware-security.md`
  - `references/blindspots/mechanical-ratchets.md`

---

## 内置零依赖扫描器（`scripts/scan_blindspots.py`）

仅依赖 Python 3.11+ 标准库：

```bash
# 快速扫描当前工作区变更与未跟踪文件
python3 scripts/scan_blindspots.py . --diff

# 对比基准分支并输出 JSON
python3 scripts/scan_blindspots.py . --diff origin/master --format json

# 为存量大型仓库生成按文件双向棘轮基线
python3 scripts/scan_blindspots.py . --update-baseline .anti-patterns-baseline.json

# CI / pre-commit 执行双向棘轮校验（新增报错，存量减少提醒收紧）
python3 scripts/scan_blindspots.py . --baseline .anti-patterns-baseline.json --strict-ratchet
```

内置规则：`PY-SILENT-EXCEPT`、`PY-DYNAMIC-ATTR`、`PY-ATTR-FALLBACK`、`ANY-ESCAPE-HATCH`、`TEST-FILE-BLOAT`、`TEST-MOCK-DENSITY`、`TEST-REAL-SLEEP`。

---

## 校验与 GitHub Actions 自动发布

仓库仅维护 `master` 单一分支。每次向 `master` 提交或发起 PR 时，[`.github/workflows/release.yml`](.github/workflows/release.yml) 会自动执行：

1. `uvx ruff check scripts/ tests/` 与 `uvx mypy --strict scripts/ tests/`
2. `python3 scripts/build_references.py --check`（校验全部 22 个规则包的 SHA-256 摘要）
3. `python3 -m unittest discover -s tests -v`
4. `npx skills` 发现与复制安装冒烟测试
5. 推送至 `master` 且版本号未打标签时，自动构建可重现的 Agent Skills Discovery `0.2.0` 发布产物（`code-anti-patterns.tar.gz`、`code-anti-patterns.zip`、`index.json`、`SHA256SUMS.txt`）并创建 GitHub Release；若配置了 `NPM_TOKEN` Secret，同时自动发布到 npm。

## 开源协议

[MIT License](LICENSE) © 2026 daojiAnime
