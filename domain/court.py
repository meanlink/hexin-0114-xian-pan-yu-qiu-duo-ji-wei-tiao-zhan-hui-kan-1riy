"""赛场回看协议。"""
from domain import tolerance
from domain.inputs import fail, integer, one, rows, text


def open_court(conn, body, role):
    court = text(body, 'court')
    league = text(body, 'league')
    max_gap = integer(body, 'max_gap', 1,50)
    frame_ms = integer(body, 'frame_ms', 10,100)


    row_id = conn.execute(
        'INSERT INTO courts (court, league, max_gap, frame_ms) VALUES (?, ?, ?, ?)',
        (court, league, max_gap, frame_ms,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT court, league, max_gap, frame_ms FROM courts WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def court_record(conn, body, role):
    court = text(body, 'court')
    item = one(
        conn,
        'SELECT * FROM courts WHERE court=?',
        (court,),
        'Unknown courts reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def league_courts(conn, body, role):
    league = text(body, 'league')

    data = rows(
        conn,
        'SELECT court,max_gap,frame_ms FROM courts WHERE league=? ORDER BY court  LIMIT 100',
        (league,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def fast_courts(conn, body, role):
    frame_ms = integer(body, 'frame_ms', 10,100)

    data = rows(
        conn,
        'SELECT court,frame_ms FROM courts WHERE frame_ms<=? ORDER BY frame_ms,court  LIMIT 100',
        (frame_ms,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def flexible_courts(conn, body, role):
    max_gap = integer(body, 'max_gap', 1,50)

    data = rows(
        conn,
        'SELECT court,max_gap FROM courts WHERE max_gap>=? ORDER BY max_gap,court  LIMIT 100',
        (max_gap,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def paused_courts(conn, body, role):
    league = text(body, 'league')

    data = rows(
        conn,
        "SELECT court,state,revision FROM courts WHERE state='paused' AND league=? ORDER BY court  LIMIT 100",
        (league,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def pause_replay(conn, body, role):
    court = text(body, 'court')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM courts WHERE court=?',
        (court,),
    )
    if previous['state'] != 'open':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE courts SET state=?, revision=revision+1 WHERE court=?',
        ('paused', court),
    )

    return dict(one(
        conn,
        'SELECT court, state, revision FROM courts WHERE court=?',
        (court,),
    ))




def retune_replay(conn,body,role):
    row=court_record(conn,body,role)
    gap=integer(body,'max_gap',1,50)
    if row['revision']!=integer(body,'revision',1) or row['state']!='open':
        fail('Reload the active court protocol',code='different_protocol')
    if gap>row['frame_ms']:
        fail('Tolerance cannot cover an entire frame',code='frame_too_coarse')
    conn.execute('UPDATE courts SET max_gap=?,revision=revision+1 WHERE court=?',(gap,row['court']))
    tolerance.rebuild_rollup(conn)
    return court_record(conn,body,role)


def court_camera_budget(conn, body, role):
    league = text(body, 'league')

    data = rows(
        conn,
        'SELECT c.court,c.max_gap,c.frame_ms,count(r.camera) cameras FROM courts c LEFT JOIN replay_cameras r USING(court) WHERE c.league=? GROUP BY c.court ORDER BY c.court LIMIT 100',
        (league,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }
