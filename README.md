# skill-lint

**English:** `skill-lint` checks the frontmatter of `SKILL.md` files: the catalog only shows `name` and `description`, so a broken one makes the skill invisible.

> 模型在决定加载哪个技能时，只看得到 `name` 和 `description` 两行。正文写得再好，这两行写歪了，技能就等于不存在。这个工具专查这两行。

![skill-lint 演示](docs/demo.gif)

## 快速事实

| 项 | 内容 |
|---|---|
| 是什么 | 检查 `SKILL.md` 文件头的命令行工具，报「会加载失败 / 不会被选中」这两类问题 |
| 给谁用 | 写 DSH / Claude Code 技能的人，以及把技能放进仓库开源的团队 |
| 要不要联网 | 不要。整个工具只读本地文件 |
| 占用多大 | 源码约 40 KB，无依赖 |
| 支持平台 | 有 Python 3.9+ 的任何系统（Windows / macOS / Linux） |
| 退出码 | `0` 没问题，`1` 有技能坏了（配 CI 用） |

## 快速开始

```powershell
# 1. 不需要安装依赖，直接用（在仓库根目录）
python -m skill_lint check path\to\skills

# 2. 只看一个问题：模型实际看到的是什么
python -m skill_lint catalog path\to\skills

# 3. 装成命令，给 CI 用（warn 也算失败）
pip install .
skill-lint check . --strict
```

`examples/` 里放着两个**故意写坏**的样例，用来演示报告长什么样：

```powershell
python -m skill_lint check examples
```

## 它检查什么

| 检查 | 判为 error 的条件 | 为什么这条会真的坏掉 |
|---|---|---|
| `frontmatter` | 没有 `---`、没闭合、`description: PDF tools: merge` 这种未加引号的冒号 | YAML 语法错误，不同加载器报错位置还不一样，有的干脆只保留冒号前那半句 |
| `name` | 缺失、含大写或下划线、超过 64 字符、和所在目录名不一致 | `/name` 和目录发现对不上，调用的和加载的不是同一个 |
| `description` | 缺失、超过 1024 字符 | 缺失 = 目录里什么都没有；超长 = 被截断，可能正好切在触发词上 |
| `trigger` | 有功能描述但没有「什么时候用」（warn） | 这是最常见的写法：`PDF tools: merge, split`。模型不知道何时该选它 |
| `links` | 正文引用的相对路径不存在（warn） | 加载后才断，属于「装上了跑不起来」 |
| `keys` | 拼错字段名，如 `allowed_tools`（warn） | 未知字段被静默忽略，你以为配了其实没配 |
| `body` | 正文超过 500 行（warn） | 每次加载都付这份 token，细节应该放 `references/` |

只报能指到具体行、具体文字的问题。没有「建议加个徽章」这类意见。

## 分数怎么算

`description` 满分 100，五项各占一块，缺哪块扣哪块：

| 项 | 分 | 看什么 |
|---|---|---|
| `trigger` | 30 | 有没有「Use when…」「用户说…时使用」这类条件句 |
| `length` | 20 | 40–1024 字符，太短匹配不上，太长被截断 |
| `concrete` | 15 | 有没有具体对象：文件名、扩展名、命令、目录 |
| `compact` | 15 | 400 字符以内，在目录里不会被挤掉 |
| `boundary` | 10 | 有没有写「不用于什么」，这是最好用的区分信号 |
| `present` | 10 | 有 `description` 本身 |

分数只是排序用的提示，**error 才是能不能加载的判定**。

## 已知限制

- 只解析 SKILL.md 文件头用的那点 YAML（标量、引号、`|`/`>` 块）。文件头里嵌 JSON 或列表会报错——这种写法本来也不该出现在这里。
- 触发词靠模式匹配，中英文各一套。写得特别的英文（比如 `"on receipt of a request"`）会被判成没有触发语，报 warn 而不是 error，不会误杀。
- 不读技能正文的语义，只查结构、链接和长度。
- 链接检查只认 Markdown 链接和带路径的反引号（`references/x.md`）；`CHANGELOG.md` 这种「技能会写出来的文件名」不当作引用。

## 改完怎么验证

```powershell
python -m unittest discover -s tests      # 19 个用例
python -m skill_lint check examples       # 期望 exit 1：一个坏、一个好
python -m skill_lint check examples\changelog-draft   # 期望 exit 0，score 100
```

## 许可证

[MIT](LICENSE)