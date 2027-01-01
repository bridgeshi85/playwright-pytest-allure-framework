# playwright-pytest-allure-framework

## 仓库结构

```
playwright-pytest-allure-framework/
├── .github/skills/               ← Planner、Generator、Healer（Triage）等 Skills
├── playwright-automation-test/   ← 主测试项目
│   ├── configs/                  ← 环境配置（env.default.yaml 等）
│   ├── fixtures/                 ← pytest fixtures（browser_fixture、report_fixture）
│   ├── pages/                    ← Page Object Model
│   ├── tests/                    ← 测试用例
│   ├── utils/                    ← 工具函数
│   ├── data/                     ← 参数化测试数据（JSON）
│   ├── specs/                    ← Planner 生成的测试规格
│   └── conftest.py
├── demo-frontend/                ← 被测前端 demo
├── jenkins/                      ← Jenkins pipeline 配置
├── docker-compose.yml
└── README.md
```

## 核心约束

- 主测试项目为 `playwright-automation-test/`，所有开发工作在该目录下进行
- `demo-frontend/`、`jenkins/`、`docker-compose.yml` 为辅助基础设施，不染指非相关变更
- commit message 遵循 conventional commits（`fix:` / `feat:` / `chore:`）
- **代码变更后必须运行 `pylint` 扫描**，确保代码质量评分不低于 8.0
  ```bash
  cd playwright-automation-test
  pylint $(find . -name "*.py" -type f ! -path "./__pycache__/*" ! -path "./.venv/*" ! -path "./venv/*" ! -path "./.claude/*") --rcfile=.pylintrc
  ```
- 代码变更后必须在测试子项目中使用项目虚拟环境运行 `python -m pytest tests` 验证回归
- 不做 spec 范围外的假设性改动，有疑问先确认

## Python 编码规范（强制）

### 风格（PEP 8）
- 4 个空格缩进；禁止混用 tab 和空格；每行最长 79 字符
- 函数/方法/变量用 `snake_case`；类用 `PascalCase`；模块级常量用 `UPPER_CASE`
- 方法之间空 1 行；顶层定义之间空 2 行

### Pythonic 写法
- 文件 I/O 和资源管理必须用 `with`
- 优先使用 f-string，不用 `%` 或 `.format()`
- 真值判断：`if items:` 不写 `if len(items) > 0:`；`if x is None:` 不写 `if x == None:`
- 简单单行转换用列表推导式；逻辑超过一行改用普通 for 循环
- 魔法数字必须命名为常量

### 类型注解与安全
- 所有函数签名必须注解参数和返回类型
- 使用内置泛型（`list[dict]`、`dict[str, str]`），不用 `typing.List` / `typing.Dict`（Python 3.9+）
- 禁止裸 `except:`，必须指定异常类型
- 诊断输出使用 `logging`，库代码和测试代码禁止 `print()`
- 脚本入口必须用 `if __name__ == "__main__":`

---

## Playwright 测试规范（强制）

### 框架约定
- 测试框架：`pytest`
- 报告：`allure`（`@allure.feature` / `@allure.story` / `@allure.title` 必须有）
- Playwright API：仅用 `playwright.sync_api`；**禁止 `async`**

### Locator 优先级（严格遵守）

| 优先级 | 策略 | 代码 |
|--------|------|------|
| 1 | `data-testid` | `page.get_by_test_id("value")` |
| 2 | 稳定 `id` | `page.locator("#stable-id")` |
| 3 | `placeholder` | `page.get_by_placeholder("value")` |
| 4 | 语义 CSS 组合 | `page.locator("tag[attr=val]")`（≤3 层，≤3 属性）|
| 5 | 文本（仅表格单元格）| `page.get_by_text("value", exact=True)` |

### 绝对禁止项
- ❌ XPath
- ❌ `time.sleep()` 等硬等待
- ❌ `page.wait_for_load_state("networkidle")`
- ❌ `assert locator.is_visible()`，必须用 `expect(locator).to_be_visible()`
- ❌ Page Object 中使用 `expect`（断言只属于测试层）
- ❌ 测试文件中直接操作 `page.locator()`（定位器封装在 Page Object）
- ❌ 动态 class（哈希后缀）、样式类（`btn-primary`）、动态 id（含数字后缀）

### 测试结构
- 每个测试必须有 `# Arrange`、`# Act`、`# Assert` 三段注释
- 一个测试只验证一个行为；测试间完全独立
- 环境配置通过 `config` fixture 获取（来自 `configs/env.{env}.yaml`）

---

## Skills 使用

在仓库根目录按 [README](README.md#playwright-skills) 将测试 Skills 安装到 Claude Code 或 Codex。

1. 用 `playwright-test-planner` 探索页面结构，生成 `specs/{feature}_spec.yaml`。
2. 用户确认规格后，用 `playwright-test-generator` 生成 POM 和测试代码。
3. 测试失败时，用 Healer（`triaging-e2e-failures`）分析 trace 并生成根因报告。

## 分支策略

- **禁止直接提交 main 分支**
- 所有修改必须按以下流程：
  1. 从 main 创建新分支（`fix/`、`feat/`、`chore/` 开头）
  2. 完成修改并提交
  3. 推送到 GitHub 后创建 PR
  4. 回复消息告知改动内容并附 PR 链接
- **例外**：如果当前已在其他非 main 分支上工作，可以直接在该分支上提交，无需新建分支或 PR
