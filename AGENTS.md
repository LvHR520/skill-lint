# AGENTS.md

给编码助手读的项目说明书。人读的版本在 [README.md](README.md)。

## 这个项目是什么

一个零依赖的 Python 命令行工具，检查 `SKILL.md` 文件头。三块代码：

| 文件 | 职责 |
|---|---|
| `skill_lint/frontmatter.py` | 只解析文件头那点 YAML，把语法错误变成 `(行号, 说明)` |
| `skill_lint/rules.py` | 六项检查 + 分数；不打印、不读环境变量 |
| `skill_lint/cli.py` | 参数、排版、退出码；stdout 强制 UTF-8 |

规则和数据分开，是为了让「改判定标准」不需要碰「改排版」。

## 怎么跑起来

```powershell
python -m skill_lint check examples
python -m skill_lint catalog examples
```

零依赖，不需要 `pip install`。要装成 `skill-lint` 命令才需要 `pip install .`。

## 验证改动的命令

```powershell
# 1. 单元测试（19 个用例：文件头解析、各项规则、发现逻辑、端到端）
python -m unittest discover -s tests

# 2. 演示样例必须复现文档里的结论：坏的那个 exit 1，好的那个 exit 0
python -m skill_lint check examples
if ($LASTEXITCODE -ne 1) { throw "坏样例没有让退出码变成 1" }
python -m skill_lint check examples\changelog-draft
if ($LASTEXITCODE -ne 0) { throw "好样例不该失败" }

# 3. 回归：真实技能库上跑一遍，不许出现 error
python -m skill_lint check ..\dsh-delivery-skills\skills --quiet
```

## 不要动的地方

| 位置 | 原因 |
|---|---|
| `examples/pdf-kit/SKILL.md` | 它是**故意**写坏的（未加引号的冒号）。「修好」它等于删掉演示的一半 |
| `examples/changelog-draft/SKILL.md` | 分数是 100，README 里引用了这个数字；改描述要同步改 README |
| `skill_lint/cli.py` 里的 `reconfigure(encoding="utf-8")` | 去掉之后，管道里输出会退回 cp936，中文全变方块，GIF 直接废掉 |

## 已知限制

- 文件头解析器只覆盖标量和 `|`/`>` 块，碰到列表/嵌套映射会报错。
- 触发词是模式匹配，不是语义判断；宁可漏报（warn）不可误杀（error）。

## 提交前

- 不要提交 `models/`、`*.log`、`__pycache__/`
- 改行为要更新 `CHANGELOG.md`
- 发版：打 `v*` tag，CI 自动构建并发布到 Release
- 推送前跑 `pwsh _factory\gate.ps1 -RepoPath .`（在产线工作区里跑）