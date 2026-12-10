"""比赛落点评议。"""
from domain.inputs import fail, integer, one, rows, text


def enter_play(conn, body, role):
    play = text(body, 'play')
    court = text(body, 'court')
    estimated = integer(body, 'estimated')
    margin = integer(body, 'margin', 1,200)
    umpire = text(body, 'umpire')


    row_id = conn.execute(
        'INSERT INTO plays (play, court, estimated, margin, umpire) VALUES (?, ?, ?, ?, ?)',
        (play, court, estimated, margin, umpire,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT play, court, estimated, margin, umpire FROM plays WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def play_record(conn, body, role):
    play = text(body, 'play')
    item = one(
        conn,
        'SELECT * FROM plays WHERE play=?',
        (play,),
        'Unknown plays reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def court_plays(conn, body, role):
    court = text(body, 'court')

    data = rows(
        conn,
        'SELECT play,estimated,margin FROM plays WHERE court=? ORDER BY estimated,play  LIMIT 100',
        (court,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def umpire_log(conn, body, role):
    umpire = text(body, 'umpire')

    data = rows(
        conn,
        'SELECT play,court,revision FROM plays WHERE umpire=? ORDER BY play  LIMIT 100',
        (umpire,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def estimate_window(conn, body, role):
    court = text(body, 'court')
    start = integer(body, 'start')
    end = integer(body, 'end')

    data = rows(
        conn,
        'SELECT play,estimated FROM plays WHERE court=? AND estimated BETWEEN ? AND ? ORDER BY estimated  LIMIT 100',
        (court, start, end,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def locked_plays(conn, body, role):
    court = text(body, 'court')

    data = rows(
        conn,
        "SELECT play,revision FROM plays WHERE court=? AND state='locked' ORDER BY play  LIMIT 100",
        (court,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.take import synchronized_extent

def lock_play(conn, body, role):
    play = text(body, 'play')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM plays WHERE play=?',
        (play,),
    )
    if previous['state'] != 'open':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE plays SET state=?, revision=revision+1 WHERE play=?',
        ('locked', play),
    )

    return dict(one(
        conn,
        'SELECT play, state, revision FROM plays WHERE play=?',
        (play,),
    ))




def find_replay(conn,body,role):
    play=play_record(conn,body,role)
    court=one(conn,'SELECT * FROM courts WHERE court=?',(play['court'],))
    if court['state']!='open':
        return {'candidates':[],'protocol':court['revision'],'reason':'court_paused'}
    candidates=[]
    for clip in rows(conn,'SELECT t.take,c.side,t.quality FROM takes t JOIN replay_cameras c USING(camera) WHERE c.court=? AND c.enabled=1 ORDER BY t.take',(play['court'],)):
        extent=synchronized_extent(conn,{'take':clip['take']},role)
        if extent['kind']!='aligned' or extent['bias_ms']>court['max_gap']:
            continue
        width=play['margin']+extent['bias_ms']
        if extent['first_ms']<=play['estimated']-width and extent['last_ms']>=play['estimated']+width:
            candidates.append({'side':clip['side'],'take':clip['take'],'epoch':extent['epoch'],'width_ms':width,'sharpness':clip['quality']})
    candidates.sort(key=lambda x:(x['side']!='line',x['width_ms'],-x['sharpness'],x['take']))
    return {'candidates':candidates[:8],'protocol':court['revision'],'reason':'aligned' if candidates else 'no_reliable_angle'}
