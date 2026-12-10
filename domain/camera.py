"""多机位时钟基线。"""
from domain import tolerance
from domain.inputs import fail, integer, one, rows, text


def install_camera(conn, body, role):
    camera = text(body, 'camera')
    court = text(body, 'court')
    side = text(body, 'side')
    baseline = integer(body, 'baseline', -500,500)
    variance = integer(body, 'variance', 0,50)
    location=one(conn,'SELECT * FROM courts WHERE court=?',(court,))
    if location['state']!='open' or side not in ('line','wide'):
        fail('Select a live court and known judging angle',code='wrong_mount')

    row_id = conn.execute(
        'INSERT INTO replay_cameras (camera, court, side, baseline, variance) VALUES (?, ?, ?, ?, ?)',
        (camera, court, side, baseline, variance,),
    ).lastrowid
    tolerance.rebuild_rollup(conn, camera)

    recorded = one(
        conn,
        'SELECT camera, court, side, baseline, variance FROM replay_cameras WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def camera_record(conn, body, role):
    camera = text(body, 'camera')
    item = one(
        conn,
        'SELECT * FROM replay_cameras WHERE camera=?',
        (camera,),
        'Unknown replay cameras reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def court_angles(conn, body, role):
    court = text(body, 'court')

    data = rows(
        conn,
        'SELECT camera,side,epoch FROM replay_cameras WHERE court=? ORDER BY side,camera  LIMIT 100',
        (court,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def timing_quality(conn, body, role):
    court = text(body, 'court')
    max_variance = integer(body, 'max_variance', 0,50)

    data = rows(
        conn,
        'SELECT camera,variance,epoch FROM replay_cameras WHERE court=? AND variance<=? ORDER BY variance,camera  LIMIT 100',
        (court, max_variance,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def unsteady_angles(conn, body, role):
    court = text(body, 'court')
    max_variance = integer(body, 'max_variance', 0,50)

    data = rows(
        conn,
        'SELECT camera,variance FROM replay_cameras WHERE court=? AND variance>? ORDER BY variance DESC,camera  LIMIT 100',
        (court, max_variance,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def baseline_near(conn, body, role):
    lower = integer(body, 'lower', -500,500)
    upper = integer(body, 'upper', -500,500)

    data = rows(
        conn,
        'SELECT camera,court,baseline FROM replay_cameras WHERE baseline BETWEEN ? AND ? ORDER BY baseline,camera  LIMIT 100',
        (lower, upper,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }




def resync_camera(conn,body,role):
    camera=camera_record(conn,body,role)
    epoch=integer(body,'epoch',1)
    corrected=integer(body,'baseline',-500,500)
    error=integer(body,'variance',0,50)
    if camera['epoch']!=epoch:
        fail('Calibration log moved to a newer epoch',code='stale_epoch')
    conn.execute('UPDATE replay_cameras SET baseline=?,variance=?,epoch=epoch+1 WHERE camera=?',(corrected,error,camera['camera']))
    tolerance.rebuild_rollup(conn, camera['camera'])
    return camera_record(conn,body,role)


def recalibration_audit(conn, body, role):
    court = text(body, 'court')
    epoch = integer(body, 'epoch', 1)
    one(
                                 conn,
                                 'SELECT 1 FROM courts WHERE court=?',
                                 (court,),
                              )

    data = rows(
        conn,
        'SELECT camera,side,baseline,variance,epoch FROM replay_cameras WHERE court=? AND epoch>=? ORDER BY epoch DESC,camera LIMIT 100',
        (court, epoch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def stale_take_counts(conn, body, role):
    court = text(body, 'court')

    data = rows(
        conn,
        'SELECT camera,take,length_ms,synced_epoch,epoch FROM takes JOIN replay_cameras USING(camera) WHERE court=? AND synced_epoch!=epoch ORDER BY camera,take LIMIT 100',
        (court,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }
