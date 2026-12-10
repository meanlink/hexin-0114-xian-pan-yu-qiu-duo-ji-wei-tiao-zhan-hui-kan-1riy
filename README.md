# 线判 · 羽球多机位挑战回看

羽球落点挑战录像与机位校时基线经在线校验后生成带同步误差和机位版号的回看定位。主要处理机位重新校时、录像不足两个帧或场地协议变化时切到人工复核。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call synchronized-extent --role viewer --body '{"take":"take-1"}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19823`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `court-record`、`league-courts`、`fast-courts`、`camera-record`、`court-angles`、`timing-quality`、`take-record`、`angle-tiles`、`takes-under-duration`、`deferred-tiles`、`synchronized-extent`、`play-record`、`court-plays`、`estimate-window`、`find-replay`、`challenge-record`、`challenge-reasons`、`pending-challenges`、`released-challenges`、`tolerance-check`、`trial-record`。
- 操作员和管理员可用 `flexible-courts`、`court-camera-budget`、`unsteady-angles`、`baseline-near`、`resync-camera`、`recalibration-audit`、`register-take`、`sharpest-tiles`、`enter-play`、`umpire-log`、`file-challenge`、`manual-reviews`、`revision-decisions`、`trial-resync`。
- 管理员专用 `open-court`、`paused-courts`、`pause-replay`、`retune-replay`、`install-camera`、`stale-take-counts`、`discard-take`、`locked-plays`、`lock-play`、`confirm-angle`、`review-angles`。

[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
