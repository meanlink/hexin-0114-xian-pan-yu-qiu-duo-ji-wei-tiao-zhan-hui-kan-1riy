"""录像片段对齐。"""
from domain import tolerance
from domain.inputs import fail, integer, one, rows, text


def register_take(conn, body, role):
    take = text(body, 'take')
    camera = text(body, 'camera')
    at_ms = integer(body, 'at_ms')
    length_ms = integer(body, 'length_ms', 1,90000)
    reported_shift = integer(body, 'reported_shift', -500,500)
    quality = integer(body, 'quality', 1,100)
    field=one(conn,'SELECT a.*,c.frame_ms FROM replay_cameras a JOIN courts c USING(court) WHERE camera=?',(camera,))
    if length_ms<field['frame_ms']*2:
        fail('Read two or more frames for a challenge',code='too_short')

    row_id = conn.execute(
        'INSERT INTO takes (take, camera, at_ms, length_ms, reported_shift, quality) VALUES (?, ?, ?, ?, ?, ?)',
        (take, camera, at_ms, length_ms, reported_shift, quality,),
    ).lastrowid
    conn.execute('UPDATE takes SET synced_epoch=? WHERE take=?',(field['epoch'],take))
    tolerance.rebuild_rollup(conn, camera)
    recorded = one(
        conn,
        'SELECT take, camera, at_ms, length_ms, reported_shift, quality FROM takes WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def take_record(conn, body, role):
    take = text(body, 'take')
    item = one(
        conn,
        'SELECT * FROM takes WHERE take=?',
        (take,),
        'Unknown takes reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def angle_tiles(conn, body, role):
    camera = text(body, 'camera')

    data = rows(
        conn,
        'SELECT take,at_ms,length_ms,quality FROM takes WHERE camera=? ORDER BY at_ms,take  LIMIT 100',
        (camera,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def takes_under_duration(conn, body, role):
    camera = text(body, 'camera')
    max_ms = integer(body, 'max_ms', 1,90000)

    data = rows(
        conn,
        'SELECT take,length_ms FROM takes WHERE camera=? AND length_ms<=? ORDER BY length_ms,take  LIMIT 100',
        (camera, max_ms,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def deferred_tiles(conn, body, role):
    court = text(body, 'court')

    data = rows(
        conn,
        "SELECT take,reported_shift,synced_epoch FROM takes JOIN replay_cameras USING(camera) WHERE court=? AND (synced_epoch!=epoch OR state='discarded') ORDER BY take  LIMIT 100",
        (court,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def sharpest_tiles(conn, body, role):
    camera = text(body, 'camera')
    min_quality = integer(body, 'min_quality', 1,100)

    data = rows(
        conn,
        'SELECT take,quality,at_ms FROM takes WHERE camera=? AND quality>=? ORDER BY quality DESC,at_ms,take  LIMIT 100',
        (camera, min_quality,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def discard_take(conn, body, role):
    take = text(body, 'take')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM takes WHERE take=?',
        (take,),
    )
    if previous['state'] != 'ready':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE takes SET state=?, revision=revision+1 WHERE take=?',
        ('discarded', take),
    )
    tolerance.rebuild_rollup(conn, previous['camera'])

    return dict(one(
        conn,
        'SELECT take, state, revision FROM takes WHERE take=?',
        (take,),
    ))




def synchronized_extent(conn,body,role):
    clip=take_record(conn,body,role)
    source=one(conn,'SELECT * FROM replay_cameras WHERE camera=?',(clip['camera'],))
    if clip['synced_epoch']!=source['epoch'] or clip['state']!='ready':
        return {'kind':'uncertain','epoch':source['epoch'],'reason':'resync_required'}
    shifted=clip['at_ms']-clip['reported_shift']
    error=abs(clip['reported_shift']-source['baseline'])+source['variance']
    return {'kind':'aligned','first_ms':shifted,'last_ms':shifted+clip['length_ms'],'bias_ms':error,'epoch':source['epoch']}
