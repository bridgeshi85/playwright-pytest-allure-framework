# 按 pytest 会话隔离测试产物

目标是按 pytest 执行批次和完整 nodeid 定位失败证据。默认分诊最近一次已完成的运行，也可明确选择历史运行。

## 1. 建立会话级目录

- 每次本地 pytest 执行创建 `output/runs/<UTC 时间戳>-<唯一后缀>/`，统一存放日志、截图、DOM、trace 和浏览器视频。
- xdist 控制进程将会话目录传给 worker，各进程写独立日志。每次测试尝试分配独立的证据目录。
- 现有 CI 和 Jenkins 保持固定上传路径，Allure 输出继续由现有 pytest 参数管理。

## 2. 写入清单并更新 latest

- 记录完整 nodeid、每次尝试的各阶段结果，以及成功保存的证据相对路径。
- 会话结束后合并 worker 记录，原子写入 manifest.json，再原子更新 output/latest 软链接。
- 全部通过的运行也更新 latest。并发会话以完成顺序为准。

## 3. 更新 skill 和 CI 取证

- 本地默认读取最新清单，也支持指定 run_id 或完整 nodeid。短名称有歧义时列出候选。旧产物可传具体 trace 路径。
- 让 CI 使用明确的会话目录打包，保留 e2e-triage-<attempt> 名称及现有包内结构。

## 4. 验收

- 验证失败运行后接一轮全通过的运行时，latest 指向后者，指定历史批次仍能查到正确失败。
- 验证参数化用例、并行 worker 和重试的证据不会混淆。
- 验证 CI 上传和手动分诊，并执行 pylint 与 pytest。
