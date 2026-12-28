# 本地测试报告

日期：2026-11-11。这份本地报告仅记录当日执行结果，不包含远程 CI 结果或独立审阅记录。

环境：Windows、CPython 3.12.14、SQLite 3.53.1、pytest 8.3.5、uv 0.12.8。源码身份由 `../ch36/asset_inventory.json` 记录，包含本次尚未提交的新实现；Git HEAD 不能单独代表全部交付内容。

| 验证 | 实际结果 | 证据 |
| --- | --- | --- |
| 固定夹具 | 30 个唯一 ID，六组各五 | `fixtures/cases.jsonl`、`test_matrix.yaml` |
| 行为套件 | 69 passed，包括 27 组三步枚举 | `reports/clean-copy-junit.xml`（同机新目录/新环境） |
| 根测试 | 77 passed，含既有 8 个结构检查 | `reports/junit.xml` |
| 本地三切片 | 3 个切片通过；PRJ-3 两进程 42→0 | Ch36 `reports/clean_copy.json`、`reports/reproduction.json` |
| 缺陷对照 | 2 工单、2 created；自报通过，独立验收 false，exit1 | `reports/regression_buggy.json` |
| 修复对照 | 1 工单、1 created；独立验收 true，exit0 | `reports/regression_fixed.json` |
| 文档 | MkDocs strict 构建通过；两章图和脚注链接检查通过 | 章节自检记录 |

根 pytest 的 `testpaths` 已纳入 `examples/ch37/tests`；既有工作流直接运行 pytest，可收集新增测试。JUnit 耗时含测试安排与释放，不作为业务延迟。示例执行无真实模型和网络；无 Hypothesis、覆盖率百分比、并发压测或跨机器结论。干净副本是同机复制当前交付文件，使用缓存离线重建，不是已发布 Git 树或第三方独立复现。

重复命令和预期退出见 `README.md`。测试失败按正文表37.2 分类；没有把关键失败静默改为跳过。原始 SQLite 可通过命令重建；报告不含凭证或真实业务资料。

## 2026-11-20 的归档结果

[多智能体实验测试](tests/test_multi_agent_studies.py)覆盖持久回执、重复消息、领取、租约、预算、环境交互和独立进程恢复。[当日 JUnit 记录](reports/study-20261120-junit.xml)中的 98 项包含原来的 77 项和 21 项补充检查。它们是当时整套测试的计数，不能用作本章任务数或当前版本的测试总数。实验条件见[项目及实验报告](../ch36/experiment_report.md)。
