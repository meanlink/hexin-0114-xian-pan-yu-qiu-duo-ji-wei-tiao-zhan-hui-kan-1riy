"""挑战单与分歧。"""
from domain.inputs import fail, integer, one, rows, text


def file_challenge(conn, body, role):
    challenge = text(body, 'challenge')
    play = text(body, 'play')
    reason = text(body, 'reason')
    category = text(body, 'category')
    if category not in ('singles','doubles'):
        fail('Choose the match format',400,'bad_format')
    if one(conn,'SELECT state FROM plays WHERE play=?',(play,))['state']!='open':
        fail('Challenge window for this play is sealed',code='no_new_challenges')

    row_id = conn.execute(
        'INSERT INTO challenges (challenge, play, reason, category) VALUES (?, ?, ?, ?)',
        (challenge, play, reason, category,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT challenge, play, reason, category FROM challenges WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def challenge_record(conn, body, role):
    challenge = text(body, 'challenge')
    item = one(
        conn,
        'SELECT * FROM challenges WHERE challenge=?',
        (challenge,),
        'Unknown challenges reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def challenge_reasons(conn, body, role):
    play = text(body, 'play')

    data = rows(
        conn,
        'SELECT reason,count(*) total FROM challenges WHERE play=? GROUP BY reason ORDER BY reason  LIMIT 100',
        (play,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def pending_challenges(conn, body, role):
    category = text(body, 'category')

    data = rows(
        conn,
        "SELECT challenge,play,status FROM challenges WHERE category=? AND status='pending' ORDER BY challenge  LIMIT 100",
        (category,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def released_challenges(conn, body, role):
    play = text(body, 'play')

    data = rows(
        conn,
        "SELECT challenge,pinned_take,pinned_epoch FROM challenges WHERE play=? AND status='released' ORDER BY challenge  LIMIT 100",
        (play,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def manual_reviews(conn, body, role):
    category = text(body, 'category')

    data = rows(
        conn,
        "SELECT challenge,play,category FROM challenges WHERE status='manual_review' AND category=? ORDER BY challenge  LIMIT 100",
        (category,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.play import find_replay


def confirm_angle(conn,body,role):
    record=challenge_record(conn,body,role)
    take=text(body,'take')
    reviewed=find_replay(conn,{'play':record['play']},role)
    selected=next((r for r in reviewed['candidates'] if r['take']==take),None)
    if selected is None or integer(body,'epoch',1)!=selected['epoch']:
        fail('No trusted frame span for that challenge',code='need_alignment')
    if record['status']!='pending':
        fail('Challenge already assigned or requires independent review',code='match_reopened')
    conn.execute("UPDATE challenges SET status='released',pinned_take=?,pinned_epoch=?,court_revision=? WHERE challenge=?",
        (take,selected['epoch'],reviewed['protocol'],record['challenge']))
    return challenge_record(conn,body,role)


def reconcile(conn):
    watch=rows(conn,"SELECT * FROM challenges WHERE status='released' ORDER BY challenge")
    changed=[]
    for entry in watch:
        decision=find_replay(conn,{'play':entry['play']},'operator')
        live={(x['take'],x['epoch']) for x in decision['candidates']}
        if (entry['pinned_take'],entry['pinned_epoch']) in live and entry['court_revision']==decision['protocol']:
            continue
        conn.execute("UPDATE challenges SET status='manual_review' WHERE challenge=?",(entry['challenge'],))
        changed.append(entry['challenge'])
    return changed


def review_angles(conn,body,role):
    return {'manual':reconcile(conn)}


def revision_decisions(conn, body, role):
    court = text(body, 'court')

    data = rows(
        conn,
        'SELECT c.challenge,c.pinned_take,c.court_revision,ca.epoch,c.pinned_epoch FROM challenges c JOIN takes t ON c.pinned_take=t.take JOIN replay_cameras ca USING(camera) WHERE ca.court=? ORDER BY c.challenge LIMIT 100',
        (court,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }
