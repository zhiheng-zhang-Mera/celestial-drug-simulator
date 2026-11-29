# 目录与调用关系

桌面启动入口为 `python -m src.app`。入口转交给 `src/frontend/app.py`，本地 WebEngine 子进程使用 `src.webview_host`。安装器按目录收集源文件和随附资料。

| 维护对象 | 实现位置 |
|---|---|
| 首页、方案、生理档案、物质、证据、文献、研究、结果、报告、设置 | `src/frontend/` 中对应的页面目录；导航和主题在该层根目录 |
| 方案输入、预检、模拟和研究证据组装 | `src/application/services/` 与 `src/application/workflows/simulation_workflow.py` |
| 暴露计算、机制、相互作用、模型适用范围、报告模型 | `src/backend/` 中相应的功能目录 |
| openFDA、Mayo、CPIC、药典检索及公共来源快照 | `src/external/` |
| SQLite 连接、快照备份、各类研究记录的查询与写入 | `src/infrastructure/persistence/` |
| 程序资源定位、本机数据库位置 | `src/infrastructure/filesystem/paths.py` |
| 来源快照的字段和完整性约束 | `src/shared/source_snapshot.py` |

方案编辑器通过应用服务生成研究输入。运行时工作流调用科学模块，组装预检、模拟结果和来源证据，再将结果返回页面。数据库查询及写入集中在仓储，涉及多条记录的保存沿用同一事务。

随程序发布的药物档案、文献审查和目录快照分别位于 `data/drugs/`、`data/evidence/`、`data/reference/`。已有本机研究数据库与外部资料缓存沿用原路径。

原有 `src.<模块名>` 入口转发至当前实现。仓库内新增调用应使用所属层的模块路径。测试文件按职责归档在 `tests/` 下，公共样本位于 `tests/fixtures/`。

## R2.2–R2.5 调用路径

- 方案编辑通过 `application/services/regimen_input.py` 调用输入检查。正式运行从 `SimulationRequest` 开始，经 `application/tasks/manager.py` 提交独立输入快照，再由 `application/workflows/simulation_workflow.py` 组装计算结果、来源证据与运行状态。页面在主线程读取结果。
- `application/contracts/simulation.py` 定义输入、预检、请求、结果、任务状态、错误和报告导出契约。已保存报告仍按原 JSON 1.1 字段读取。
- 编辑窗口持有本机研究会话。服务选择 Repository，基础设施管理 SQLite 连接、事务、版本登记及关闭。外部来源与模拟核心共同读取 `shared/substance_profiles.py` 中的物质档案。
- `infrastructure/filesystem/json_storage.py` 先写同目录临时文件，再替换报告或缓存目标。各来源原有状态继续保留；服务交付的 `delivery` 字段补充来源、时间、缓存状态、版本、摘要和错误。
- 依赖规则可通过 `python -B tools/check_architecture.py` 静态检查。[本轮收工验收记录](r2.5-acceptance.md)
