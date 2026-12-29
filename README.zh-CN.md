# code-anti-patterns

[![Release](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml/badge.svg?branch=master)](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/daojiAnime/code-anti-patterns)](https://skills.sh/daojiAnime/code-anti-patterns)

[English](README.md) | 简体中文

**单一入口、渐进式披露（L1 / L2 / L3）的代码与 Vibe Coding 反模式审计 Skill**，覆盖 Python、Rust、TypeScript、React 以及测试膨胀、死代码收敛、证据门禁、上下文感知安全与可配置机械棘轮。

整体遵循 **「框架 + 诊断指导 + 启发式工具（具体实现交由模型判断）」** 的克制设计：规则包与扫描命中仅作为待核验的假设与视角，结合目标仓库真实语境做取舍，不强加一刀切写法。内置 **22 个 SHA-256 校验规则包**（17 个上游规范编译 + 5 个自撰补盲视角包）与 **零依赖 AST 扫描脚本**。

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
  ├─► L1（默认）     通用 AI 坏味道 + 仅加载匹配后缀的语言包
  │                  （.py / .rs / .ts / .tsx / .jsx）+ 可选 diff 雷达
  │
  ├─► L2（按需）     仅在命中对应盲区信号时披露：
  │                  • 测试膨胀与假验证
  │                  • 删除优先与死代码收敛
  │                  • 证据驱动 Input-Trace 合并门禁
  │                  • 上下文感知安全与信任边界校准
  │
  └─► L3（固化）     零依赖启发式 AST 扫描 + 可配置按文件双向棘轮
                     （scripts/scan_blindspots.py）接入 CI / pre-commit
```

### 核心原则与克制

1. **仓库语境优先**：目标仓库的 `AGENTS.md`、`CODING_STANDARDS.md`、既有架构与 linter 配置高于通用社区规则。
2. **视角而非教条**：将规则包与扫描命中视作待上下文核验的信号；对于合理、克制或有意为之的实现，保持原样避免无谓重构。
3. **尊重有意留存的资产**：删除前核验设计档案、已应用迁移、生成契约、参考语料以及框架/RPC/插件/FFI/CLI 等隐式入口。
4. **提供框架而非微操**：高优先级问题需附带具体输入/故障传播链，并给出与仓库体量相匹配的修复方向，把具体实现细节交由模型自行权衡。

---

## 规则包目录（共 22 个）

- **通用核心（3，编译）**：`anti-defensive.md`、`karpathy-llm-pitfalls.md`、`code-simplification.md`
- **Python（4，编译）**：`ruff-anti-patterns.md`、`google-python-style.md`、`dignified-python.md`、`architecture-and-dataclasses.md`
- **Rust（3，编译）**：`clippy-anti-patterns.md`、`microsoft-pragmatic-rust.md`、`rust-design-anti-patterns.md`
- **TypeScript（3，编译）**：`typescript-eslint-strict.md`、`google-ts-style.md`、`ts-anti-slop-rules.md`
- **React（4，编译）**：`react-no-unnecessary-effects.md`、`react-purity-rules.md`、`eslint-react-rules.md`、`posthog-and-vercel-react.md`
- **补盲视角包（5，自撰）**：
  - `references/blindspots/test-and-verification-bloat.md`
  - `references/blindspots/deletion-and-dead-weight.md`
  - `references/blindspots/evidence-trace-gate.md`
  - `references/blindspots/context-aware-security.md`
  - `references/blindspots/mechanical-ratchets.md`

---

## 内置零依赖扫描器（`scripts/scan_blindspots.py`）

仅依赖 Python 3.11+ 标准库，所有阈值均可通过 CLI 参数按仓库调整：

```bash
# 快速扫描当前工作区变更与未跟踪文件
python3 scripts/scan_blindspots.py . --diff

# 对比基准分支并输出 JSON
python3 scripts/scan_blindspots.py . --diff origin/master --format json

# 按仓库习惯自定义启发式阈值
python3 scripts/scan_blindspots.py . --max-test-file-lines 2000 --mock-threshold 40 --sleep-threshold 0.5

# 为存量大型仓库生成按文件双向棘轮基线
python3 scripts/scan_blindspots.py . --update-baseline .anti-patterns-baseline.json

# CI / pre-commit 执行双向棘轮校验（新增报错，存量减少提醒收紧）
python3 scripts/scan_blindspots.py . --baseline .anti-patterns-baseline.json --strict-ratchet
```

启发式规则：`PY-SILENT-EXCEPT`、`PY-DYNAMIC-ATTR`、`PY-ATTR-FALLBACK`、`ANY-ESCAPE-HATCH`、`TEST-FILE-BLOAT`、`TEST-MOCK-DENSITY`、`TEST-REAL-SLEEP`。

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
