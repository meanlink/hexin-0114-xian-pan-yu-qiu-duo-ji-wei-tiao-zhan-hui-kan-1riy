# 线判 · 羽球多机位挑战回看值班交接

上游提供羽球落点挑战录像与机位校时基线，下游采用带同步误差和机位版号的回看定位。

机位重新校时、录像不足两个帧或场地协议变化时切到人工复核。在线计算依据为以偏移和误差修正录像窗并按机位、误差及清晰度排序。

## 模块和业务规则

- 赛场回看协议。场馆最大同步偏差与录像帧间隔绑定协议版次。停用比赛场会使未结申诉回到人工复核。
- 多机位时钟基线。机位保持拍摄侧与外部校时量。机位校时变更后，旧录像需重新对齐方可确定片段。
- 录像片段对齐。片段必须至少覆盖两个录像帧。显示原始与归一化时窗，估算误差超限或同机位标识重叠均应复核。
- 比赛落点评议。争议落点的原始时序和判定容差与比赛场衔接，按侧面与宽景分别比较候选。
- 挑战单与分歧。挑战单保存赛制和原因，签证时须重算机位同步影响与录像版本。

## 使用演示记录走完整班次

1. `synchronized-extent`（viewer）提交 `{"take": "take-1"}`。响应状态 200，核对 `{"kind": "aligned", "first_ms": 460, "bias_ms": 2}`。
2. `find-replay`（viewer）提交 `{"play": "play-9"}`。响应状态 200，核对 `{"reason": "aligned"}`。
3. `confirm-angle`（admin）提交 `{"challenge": "protest-1", "take": "take-1", "epoch": 1}`。响应状态 200，核对 `{"pinned_take": "take-1"}`。
4. `resync-camera`（operator）提交 `{"camera": "cam-n", "epoch": 1, "baseline": 46, "variance": 6}`。响应状态 200，核对 `{"epoch": 2}`。
5. `synchronized-extent`（viewer）提交 `{"take": "take-1"}`。响应状态 200，核对 `{"kind": "uncertain"}`。
6. `find-replay`（viewer）提交 `{"play": "play-9"}`。响应状态 200，核对 `{"reason": "no_reliable_angle"}`。
