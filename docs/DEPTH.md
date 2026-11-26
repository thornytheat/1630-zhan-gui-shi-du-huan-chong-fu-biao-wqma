# 模块与边界验证

所属领域 AI/ML，子方向 传统ML。

## 功能模块

| 序号 | 模块 | 职责 | 实现 | 测试 |
| --- | --- | --- | --- | --- |
| M1 | display_readings | 单据接入与时点裁决 | `src/vellumclimate/display_readings/service.py` | `tests/test_display_readings.py` |
| M2 | buffer_signature | 业务特征与时点档案 | `src/vellumclimate/buffer_signature/service.py` | `tests/test_buffer_signature.py` |
| M3 | humidity_smoother | 训练、估计与基线 | `src/vellumclimate/humidity_smoother/service.py` | `tests/test_humidity_smoother.py` |
| M4 | exhibit_holdout | 时间回放与核验 | `src/vellumclimate/exhibit_holdout/service.py` | `tests/test_exhibit_holdout.py` |
| M5 | gallery_variance | 群组偏移与可信分派 | `src/vellumclimate/gallery_variance/service.py` | `tests/test_gallery_variance.py` |
| M6 | climate_slots | 业务锁与资源分派 | `src/vellumclimate/climate_slots/service.py` | `tests/test_climate_slots.py` |
| M7 | condition_card | 逐单证据与资源守恒 | `src/vellumclimate/condition_card/service.py` | `tests/test_condition_card.py` |
| M8 | conservation_book | 版本登记与追溯 | `src/vellumclimate/conservation_book/service.py` | `tests/test_conservation_book.py` |

## 易错边界

| 用例 | 业务后果 | 处理位置 | 验证位置 |
| --- | --- | --- | --- |
| TRAP-14 | 同版本异值隔离，较旧修订不能复活 | `src/vellumclimate/display_readings/service.py` | `tests/test_display_readings.py::test_conflicting_revision_is_quarantined` |
| TRAP-19 | 业务锁优先，未获准的单据不消耗资源 | `src/vellumclimate/climate_slots/service.py` | `tests/test_climate_slots.py::test_prohibited_entries_never_spend` |
| TRAP-26 | 使用过期版本登记被拒，保留前次结果 | `src/vellumclimate/conservation_book/service.py` | `tests/test_conservation_book.py::test_stale_generation_keeps_prior` |
| TRAP-32 | 零方差业务特征仍有有界尺度 | `src/vellumclimate/buffer_signature/service.py` | `tests/test_buffer_signature.py::test_zero_variance_uses_unit_scale` |
| TRAP-42 | 训练冻结后到达的单据或回执不会回填 | `src/vellumclimate/buffer_signature/service.py` | `tests/test_buffer_signature.py::test_future_and_late_measurements_do_not_fit` |
| TRAP-43 | 训练与独立回放的单据按时段隔离 | `src/vellumclimate/exhibit_holdout/service.py` | `tests/test_exhibit_holdout.py::test_holdout_separates_ordered_periods` |
| TRAP-44 | 稀疏或常量参考出现越界值时拦住自动分派 | `src/vellumclimate/gallery_variance/service.py` | `tests/test_gallery_variance.py::test_constant_distribution_detects_outside` |
| TRAP-53 | 同批重排仍得到相同证据和决策 | `src/vellumclimate/condition_card/service.py` | `tests/test_condition_card.py::test_report_is_permutation_invariant` |
| TRAP-54 | 单笔推理与合并调用的结果一致 | `src/vellumclimate/humidity_smoother/service.py` | `tests/test_humidity_smoother.py::test_score_is_batch_invariant` |
