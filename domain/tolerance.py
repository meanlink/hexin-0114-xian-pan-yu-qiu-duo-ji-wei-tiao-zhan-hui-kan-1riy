"""机位超差查询与试校快照。

录像片段对机位校时单的残余时差为 ``reported_shift - baseline``：正数表示报快，
负数表示报慢。场地容差取自赛场协议 ``courts.max_gap``，残余时差绝对值大于容差
才算超差，刚好等于容差（含 5 毫秒）仍合格。已撤片（state='discarded'）的录像
不参与本次校时以来的判定。
"""
from domain.inputs import fail, integer, one, rows, text

# 试校快照只追加，不回写在用校时单；撤片后历史试校仍按当时快照查询。
_TRIAL_FIELDS = (
    'trial_key', 'camera', 'court', 'role', 'active_baseline', 'trial_baseline',
    'tolerance_ms', 'over_tolerance_takes', 'recovered_takes', 'created_at',
)


def rebuild_rollup(conn, camera=None):
    """重建单台或全场机位的超差汇总，供查询走预计算路径。"""
    params = ()
    scope = ''
    if camera is not None:
        scope = 'WHERE c.camera = ?'
        params = (camera,)
    conn.execute(
        f'''
        INSERT INTO camera_tolerance_rollup
            (camera, court, tolerance_ms, over_tolerance_takes, worst_abs_shift)
        SELECT c.camera, c.court, o.max_gap,
               COALESCE(SUM(
                   CASE WHEN ABS(t.reported_shift - c.baseline) > o.max_gap
                        THEN 1 ELSE 0 END), 0),
               COALESCE(MAX(ABS(t.reported_shift - c.baseline)), 0)
          FROM replay_cameras c
          JOIN courts o ON o.court = c.court
     LEFT JOIN takes t ON t.camera = c.camera AND t.state = 'ready'
          {scope}
      GROUP BY c.camera
             ON CONFLICT(camera) DO UPDATE SET
               court = excluded.court,
               tolerance_ms = excluded.tolerance_ms,
               over_tolerance_takes = excluded.over_tolerance_takes,
               worst_abs_shift = excluded.worst_abs_shift
        ''',
        params,
    )


def tolerance_check(conn, body, role):
    """返回场地内超差台数与建议试校机号（局间只够试校一台）。"""
    court = text(body, 'court')
    one(conn, 'SELECT 1 FROM courts WHERE court=?', (court,), 'Unknown courts reference')
    data = rows(
        conn,
        '''
        SELECT r.camera, c.side, r.tolerance_ms, r.over_tolerance_takes, r.worst_abs_shift
          FROM camera_tolerance_rollup r
          JOIN replay_cameras c ON c.camera = r.camera
         WHERE r.court = ? AND r.over_tolerance_takes > 0
      ORDER BY r.over_tolerance_takes DESC, r.worst_abs_shift DESC, r.camera ASC
         LIMIT 100
        ''',
        (court,),
    )
    tolerance = one(
        conn, 'SELECT max_gap AS tolerance_ms FROM courts WHERE court=?', (court,),
    )['tolerance_ms']
    return {
        'court': court,
        'tolerance_ms': tolerance,
        'over_tolerance_cameras': len(data),
        'suggested_camera': data[0]['camera'] if data else None,
        'cameras': data,
    }


def trial_resync(conn, body, role):
    """试填校时单：只记录快照与可回到容差内的片段数，不改在用校时单。"""
    trial_key = text(body, 'trial_key')
    camera = text(body, 'camera')
    trial_baseline = integer(body, 'trial_baseline', -500, 500)

    previous = conn.execute(
        'SELECT * FROM resync_trials WHERE trial_key=?', (trial_key,),
    ).fetchone()
    if previous is not None:
        if previous['camera'] != camera or previous['trial_baseline'] != trial_baseline:
            fail('Trial key was already used with different parameters', code='trial_key_conflict')
        return {key: previous[key] for key in _TRIAL_FIELDS}

    source = one(
        conn,
        '''
        SELECT c.*, o.max_gap AS tolerance_ms
          FROM replay_cameras c JOIN courts o ON o.court = c.court
         WHERE c.camera=?
        ''',
        (camera,),
        'Unknown replay cameras reference',
    )
    active_baseline = source['baseline']
    tolerance = source['tolerance_ms']

    over_tolerance_takes = 0
    recovered_takes = 0
    clips = conn.execute(
        "SELECT reported_shift FROM takes WHERE camera=? AND state='ready'",
        (camera,),
    )
    for clip in clips:
        old_residual = clip['reported_shift'] - active_baseline
        new_residual = clip['reported_shift'] - trial_baseline
        was_over = abs(old_residual) > tolerance
        if was_over:
            over_tolerance_takes += 1
            if abs(new_residual) <= tolerance:
                recovered_takes += 1

    conn.execute(
        '''
        INSERT INTO resync_trials
            (trial_key, camera, court, role, active_baseline, trial_baseline,
             tolerance_ms, over_tolerance_takes, recovered_takes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (trial_key, camera, source['court'], role, active_baseline, trial_baseline,
         tolerance, over_tolerance_takes, recovered_takes),
    )
    recorded = one(
        conn, 'SELECT * FROM resync_trials WHERE trial_key=?', (trial_key,),
    )
    return {key: recorded[key] for key in _TRIAL_FIELDS}


def trial_record(conn, body, role):
    trial_key = text(body, 'trial_key')
    item = one(
        conn,
        'SELECT * FROM resync_trials WHERE trial_key=?',
        (trial_key,),
        'Unknown resync trial reference',
    )
    return {**{key: item[key] for key in _TRIAL_FIELDS}, 'found': True}
