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
