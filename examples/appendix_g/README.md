# Appendix G · Local fault cases / 附录 G 故障复现

[Appendix G in English](../../docs/en/appendix_g_failures.md) · [中文附录 G](../../docs/zh/appendix_g_failures.md)

The driver checks 24 synthetic fault cases using local fixtures. Run it from the repository root in an environment with Python 3.12 and the test dependencies installed. Choose a fresh directory for each run. The tests do not call a remote model or require access to an external service.

```sh
python -B examples/appendix_g/reproduce.py --output outputs/check-g
python -B -m pytest tests/appendix_g
```

## Interpreting the output · 如何读取结果

| Artifact | Evidence |
| --- | --- |
| `summary.json` | Counts of local assertions. A passing case may require an escalation or an unresolved outcome. |
| `cases.jsonl` | State before and after the injected fault, checks, and the business outcome |
| `fault_register.jsonl` | Links between a case, its inputs, the executed code, and current evidence |
| `required_inputs.json` | Content hashes of the files needed to reproduce the cases |
| `optional_provenance.json` | Availability of historical material, recorded separately from the current run |
| `upstream_readonly_check.json` | Inputs that changed, if any, during the run |

[故障分类](catalog.py)按模型输出、计划与工具、状态与知识、运行时交互、安全与治理五类组织。判读时应逐条查看控制断言和业务结果。即使 24 项断言都满足，其中仍可能有需要人工接管的任务。

[运行程序](reproduce.py)的 `REQUIRED_INPUTS` 列出必需的代码和合成输入。缺少必需文件会导致执行失败。历史报告仅提供溯源线索，缺失时标记为 `not_packaged`。即使报告存在且内容摘要匹配，也只能说明文件字节一致。重建当前结果时仍须核对本次输入、状态变化和验收记录。

[独立目录测试](../../tests/appendix_g/test_clean_source_bundle.py)从公开输入重建结果，并验证缺少必需文件、断言不成立和历史报告缺失这三种情况。`--output` 也可以指向仓库外的空目录。

恢复语义：unknown 保留不确定；停止或升级不是任务成功；补偿完成不等于原工单完成；本地操作 committed 不等于工单 submitted。R01 的 SQLite 行是 open，与另行引用的 Ch13-011 草稿案例不同。R03 不撤销 effect_exists；R04 只演示文件损坏及恢复检查，不声称实际杀进程。S04 的损坏分支保持未决，配对副本是对照，不自动清理重复工单。
