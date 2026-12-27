# Chapter 13 · Verifying an outcome / 第13章 结果核验

From the repository root, write a new report and compare it with the [archived report](acceptance_report.json). The command runs 20 deterministic traces and never retries a write.

从仓库根目录执行。`--output` 指向新的报告文件，避免覆盖现有归档。

```powershell
python examples/ch13/run_experiment.py --output outputs/check-13/report.json
python -m pytest tests/ch13
```

20 条轨迹的预期标签单独保存。读取快照与判定结果使用不同代码路径，数据和标签仍由同一作者编制，未做独立标注。

按轨迹号核对[输入事件](trajectory_examples.jsonl)、[只读快照](mock_snapshots.json)和[预期标签](oracle.jsonl)。[核验程序](verify.py)返回三值判定和[恢复建议](recovery_decision_tree.md)。报告的 `rows` 记录逐条判断，`source_sha256` 记录输入和程序的摘要。

已运行结果、环境、SHA-256、逐条证据与查询数见acceptance_report.json；写入恢复未执行。输入原创，随仓库MIT；引用全文不在本目录，不公开上传。

正文配图采用 SVG，位于 docs/images/ch13/figures/。
