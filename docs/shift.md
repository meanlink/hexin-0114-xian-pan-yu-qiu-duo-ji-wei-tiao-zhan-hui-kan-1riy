# 线判 · 羽球多机位挑战回看值班交接

上游提供羽球落点挑战录像与机位校时基线，下游采用带同步误差和机位版号的回看定位。

机位重新校时、录像不足两个帧或场地协议变化时切到人工复核。在线计算依据为以偏移和误差修正录像窗并按机位、误差及清晰度排序。

## 模块和业务规则

- 赛场回看协议。场馆最大同步偏差与录像帧间隔绑定协议版次。停用比赛场会使未结申诉回到人工复核。
- 多机位时钟基线。机位保持拍摄侧与外部校时量。机位校时变更后，旧录像需重新对齐方可确定片段。
- 录像片段对齐。片段必须至少覆盖两个录像帧。显示原始与归一化时窗，估算误差超限或同机位标识重叠均应复核。
- 比赛落点评议。争议落点的原始时序和判定容差与比赛场衔接，按侧面与宽景分别比较候选。
- 挑战单与分歧。挑战单保存赛制和原因，签证时须重算机位同步影响与录像版本。
- 局间不稳机位。片段对校时单的残余时差为 `reported_shift - baseline`，报快报慢都看绝对值；超出场地容差（`courts.max_gap`）才算超差，刚好等于容差仍合格，已撤片不参与。`tolerance-check` 读取预计算汇总返回超差台数与建议试校机号，局间只够试校一台。`trial-resync` 只追加试校快照、不回写在用校时单，凭 `Idempotency-Key` 重试不重复记账，撤片后仍可用 `trial-record` 查到当时的机号、原有超差段数与回到容差内的段数。

## 局间试校流程

1. `tolerance-check`（viewer/operator/admin）提交 `{"court": "COURT32"}`，读取 `over_tolerance_cameras`（超差台数）与 `suggested_camera`（按超差段数、最大残余时差、机号排序后的首台）。
2. `trial-resync`（operator/admin）提交 `{"trial_key": "trial-1", "camera": "camera-wide-02", "trial_baseline": 52}`。响应给出 `active_baseline`（在用校时单，保持不变）、`over_tolerance_takes`（当时超差段数）与 `recovered_takes`（试填后残余时差回到容差内的段数）。同一 `Idempotency-Key` 重试返回同一快照。
3. 晚到撤片走 `discard-take`，只影响之后的 `tolerance-check`；试校快照不可变，`trial-record` 凭 `trial_key` 永远返回试校当时的数字。


## 使用演示记录走完整班次

1. `synchronized-extent`（viewer）提交 `{"take": "take-1"}`。响应状态 200，核对 `{"kind": "aligned", "first_ms": 460, "bias_ms": 2}`。
2. `find-replay`（viewer）提交 `{"play": "play-9"}`。响应状态 200，核对 `{"reason": "aligned"}`。
3. `confirm-angle`（admin）提交 `{"challenge": "protest-1", "take": "take-1", "epoch": 1}`。响应状态 200，核对 `{"pinned_take": "take-1"}`。
4. `resync-camera`（operator）提交 `{"camera": "cam-n", "epoch": 1, "baseline": 46, "variance": 6}`。响应状态 200，核对 `{"epoch": 2}`。
5. `synchronized-extent`（viewer）提交 `{"take": "take-1"}`。响应状态 200，核对 `{"kind": "uncertain"}`。
6. `find-replay`（viewer）提交 `{"play": "play-9"}`。响应状态 200，核对 `{"reason": "no_reliable_angle"}`。
