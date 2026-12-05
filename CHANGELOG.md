# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## v0.1.0 - 2026-12-05

### 新增

- `check`：六项检查（文件头、name、description、触发语、相对链接、正文长度），每项给 ok/warn/error 和一句能指到具体行的话。
- `catalog`：原样打印模型加载前看到的内容（name + description），用来解释「为什么我的技能没被选中」。
- `--json` 给 CI 用，`--strict` 把 warn 也算失败，`--quiet` 只留问题行。
- `description` 0–100 分：触发语 30、长度 20、具体对象 15、紧凑 15、边界 10、存在 10。
- `examples/` 两个样例：一个故意写坏（未加引号的冒号 + 无触发语 + 断链），一个满分，报告可直接对照。

### 已知限制

- 文件头解析只覆盖标量与 `|`/`>` 块，不支持列表和嵌套映射。
- 触发语是模式匹配，中英文各一套；宁可漏报（warn）不误杀（error）。