# Ch37 分层行为测试

唯一被测实现位于 `../ch36/src/book_reference/`。本目录只维护固定夹具、测试、受控缺陷探针和证据。MIT 许可见仓库根目录 `LICENSE`。

从仓库根目录执行（根项目测试依赖已固定）：

```powershell
uv sync --extra test --locked
uv run pytest examples/ch37/tests --junit-xml=outputs/ch37-junit.xml
uv run pytest
```

运行环境要求 Python 3.12，与 Ch36 清单保持一致；若首次安装，先确保根虚拟环境采用该版本。`fixtures/cases.jsonl` 有 **30 个唯一固定夹具**，六组各五；测试使用独立临时目录，直接读 SQLite 作用表及事件。另有 27 组三步有限序列检查和配置/回归检查。夹具数、测试项数与任务成功率不是同一指标。没有运行真实语言模型、Hypothesis、覆盖率测量或分布式并发压测。

职责映射见 `test_matrix.yaml`，端到端索引见 `e2e_scenarios.jsonl`，人可读报告见 `ci_test_report.md`。EE 场景主要从应用入口 `Engine.run` 到本地存储；另有公开 CLI 的三切片子进程检查，范围分别标明。

## 能失败的缺陷对照

下面第一条应退出 **1**，第二条应退出 **0**；各用新目录：

```powershell
uv run python examples/ch37/regression_probe.py --client buggy --output outputs/ch37-buggy
uv run python examples/ch37/regression_probe.py --client fixed --output outputs/ch37-fixed
```

故障客户端仅存在于探针脚本：每次重试换 operation ID，服务依法创建两条记录。两者都可自报 completed，独立验收分别为 false / true。正式 Engine 没有切换为该缺陷实现的配置。测试中的回归断言既检查受控缺陷确实可被捕获，也检查正常恢复只产生一个作用。

报告归档在 `reports/`，只代表 2026-11-11 同机自检。第一次克隆运行无需依赖既有报告；以本次生成输出为准。测试已加入根 `pyproject.toml` 的 testpaths，现有 CI 的 pytest 入口会收集；这些归档记录仅对应所列日期和本地环境。

## 2026-11-20 的归档结果

[多智能体实验测试](tests/test_multi_agent_studies.py)覆盖持久回执、重复消息、领取、租约、预算、环境交互和独立进程恢复。[当日 JUnit 记录](reports/study-20261120-junit.xml)中的 98 项包含原来的 77 项和 21 项补充检查。它们是当时整套测试的计数，不能用作本章任务数或当前版本的测试总数。实验条件见[项目及实验报告](../ch36/experiment_report.md)。
