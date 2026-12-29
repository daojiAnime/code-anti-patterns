# code-anti-patterns

[![Release](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml/badge.svg?branch=master)](https://github.com/daojiAnime/code-anti-patterns/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![skills.sh](https://skills.sh/b/daojiAnime/code-anti-patterns)](https://skills.sh/daojiAnime/code-anti-patterns)

[English](README.md) | 简体中文

用于审查代码与 Vibe Coding 反模式的 Agent Skill，按 L1 / L2 / L3 三层渐进加载，覆盖 Python、Rust、TypeScript、React，以及测试膨胀、冗余代码清理、证据门禁、安全边界与双向棘轮。

这套 Skill 只提供框架、判断视角和辅助脚本，具体怎么改交由模型结合代码库自行决定：规则包与扫描命中只是待核实的线索，需对照目标仓库的真实上下文取舍，不强加一刀切写法。内置 22 个带 SHA-256 校验的规则包（17 个编译自上游规范，5 个针对常见盲区编写）和一个零依赖的 AST 扫描脚本。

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

1. **仓库约定优先**：目标仓库的 `AGENTS.md`、`CODING_STANDARDS.md`、既有架构与 linter 配置优先于通用社区规则。
2. **当成线索，不当教条**：规则包和扫描命中都需要放回上下文核实；原本合理、克制或有意为之的写法保持原样，避免无谓改动。
3. **删前先查留存资料与隐式入口**：提议删除前，先核对设计档案、已执行的迁移、生成契约、参考语料，以及框架、RPC、插件、FFI、CLI 等隐式入口。
4. **给方向，不替模型微操**：高严重度问题需给出具体的触发输入和故障传播路径，建议与仓库规模相匹配的改法，具体实现细节留给模型权衡。

---

## 规则包目录（共 22 个）

- **通用核心（3，编译）**：`anti-defensive.md`、`karpathy-llm-pitfalls.md`、`code-simplification.md`
- **Python（4，编译）**：`ruff-anti-patterns.md`、`google-python-style.md`、`dignified-python.md`、`architecture-and-dataclasses.md`
- **Rust（3，编译）**：`clippy-anti-patterns.md`、`microsoft-pragmatic-rust.md`、`rust-design-anti-patterns.md`
- **TypeScript（3，编译）**：`typescript-eslint-strict.md`、`google-ts-style.md`、`ts-anti-slop-rules.md`
- **React（4，编译）**：`react-no-unnecessary-effects.md`、`react-purity-rules.md`、`eslint-react-rules.md`、`posthog-and-vercel-react.md`
- **深度盲区（5，编写）**：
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

仓库只维护 `master` 单一分支。向 `master` 推送代码或发起 PR 时，[`.github/workflows/release.yml`](.github/workflows/release.yml) 会运行以下检查：

1. `uvx ruff check scripts/ tests/` 与 `uvx mypy --strict scripts/ tests/`
2. `python3 scripts/build_references.py --check`（核对全部 22 个规则包的 SHA-256 摘要）
3. `python3 -m unittest discover -s tests -v`
4. `npx skills` 发现与复制安装冒烟测试

推送至 `master` 且版本号尚未打标签时，工作流会构建可复现的 Agent Skills Discovery `0.2.0` 发布产物（`code-anti-patterns.tar.gz`、`code-anti-patterns.zip`、`index.json`、`SHA256SUMS.txt`）并创建 GitHub Release；若配置了 `NPM_TOKEN` Secret，也会同步发布到 npm。

## 开源协议

[MIT License](LICENSE) © 2026 daojiAnime
