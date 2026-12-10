"""业务命令和角色边界。"""
from domain import court, camera, take, play, challenge, tolerance

OPERATIONS = {
    'open-court': (court.open_court, ('admin',)),
    'court-record': (court.court_record, ('viewer', 'operator', 'admin')),
    'league-courts': (court.league_courts, ('viewer', 'operator', 'admin')),
    'fast-courts': (court.fast_courts, ('viewer', 'operator', 'admin')),
    'flexible-courts': (court.flexible_courts, ('operator', 'admin')),
    'paused-courts': (court.paused_courts, ('admin',)),
    'pause-replay': (court.pause_replay, ('admin',)),
    'retune-replay': (court.retune_replay, ('admin',)),
    'court-camera-budget': (court.court_camera_budget, ('operator', 'admin')),
    'install-camera': (camera.install_camera, ('admin',)),
    'camera-record': (camera.camera_record, ('viewer', 'operator', 'admin')),
    'court-angles': (camera.court_angles, ('viewer', 'operator', 'admin')),
    'timing-quality': (camera.timing_quality, ('viewer', 'operator', 'admin')),
    'unsteady-angles': (camera.unsteady_angles, ('operator', 'admin')),
    'baseline-near': (camera.baseline_near, ('operator', 'admin')),
    'resync-camera': (camera.resync_camera, ('operator', 'admin')),
    'recalibration-audit': (camera.recalibration_audit, ('operator', 'admin')),
    'stale-take-counts': (camera.stale_take_counts, ('admin',)),
    'register-take': (take.register_take, ('operator', 'admin')),
    'take-record': (take.take_record, ('viewer', 'operator', 'admin')),
    'angle-tiles': (take.angle_tiles, ('viewer', 'operator', 'admin')),
    'takes-under-duration': (take.takes_under_duration, ('viewer', 'operator', 'admin')),
    'deferred-tiles': (take.deferred_tiles, ('viewer', 'operator', 'admin')),
    'sharpest-tiles': (take.sharpest_tiles, ('operator', 'admin')),
    'discard-take': (take.discard_take, ('admin',)),
    'synchronized-extent': (take.synchronized_extent, ('viewer', 'operator', 'admin')),
    'tolerance-check': (tolerance.tolerance_check, ('viewer', 'operator', 'admin')),
    'trial-resync': (tolerance.trial_resync, ('operator', 'admin')),
    'trial-record': (tolerance.trial_record, ('viewer', 'operator', 'admin')),
    'enter-play': (play.enter_play, ('operator', 'admin')),
    'play-record': (play.play_record, ('viewer', 'operator', 'admin')),
    'court-plays': (play.court_plays, ('viewer', 'operator', 'admin')),
    'umpire-log': (play.umpire_log, ('operator', 'admin')),
    'estimate-window': (play.estimate_window, ('viewer', 'operator', 'admin')),
    'locked-plays': (play.locked_plays, ('admin',)),
    'lock-play': (play.lock_play, ('admin',)),
    'find-replay': (play.find_replay, ('viewer', 'operator', 'admin')),
    'file-challenge': (challenge.file_challenge, ('operator', 'admin')),
    'challenge-record': (challenge.challenge_record, ('viewer', 'operator', 'admin')),
    'challenge-reasons': (challenge.challenge_reasons, ('viewer', 'operator', 'admin')),
    'pending-challenges': (challenge.pending_challenges, ('viewer', 'operator', 'admin')),
    'released-challenges': (challenge.released_challenges, ('viewer', 'operator', 'admin')),
    'manual-reviews': (challenge.manual_reviews, ('operator', 'admin')),
    'confirm-angle': (challenge.confirm_angle, ('admin',)),
    'review-angles': (challenge.review_angles, ('admin',)),
    'revision-decisions': (challenge.revision_decisions, ('operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
# trial-resync deliberately stores a request-key reply so the same trial can be
# retried and re-read even after later withdrawals change the live cameras.
REPLAYABLE = frozenset({'trial-resync'})
NO_REPLAY = frozenset(OPERATIONS) - REPLAYABLE


def worker_once(conn):
    challenge.reconcile(conn)
