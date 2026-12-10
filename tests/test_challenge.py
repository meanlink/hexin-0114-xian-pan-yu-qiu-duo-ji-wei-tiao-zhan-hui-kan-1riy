from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('challenge-record', {'challenge': 'protest-1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'file-challenge', {'challenge': None, 'play': 'play-9', 'reason': 'line', 'category': 'doubles'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'challenge-record', {'challenge': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'file-challenge', {'challenge': 'protest-1', 'play': 'play-9', 'reason': 'line', 'category': 'doubles'}, role='operator', code='constraint')

    def test_challenge_reasons(self):
        response = self.call('challenge-reasons', {'play': 'play-9'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_pending_challenges(self):
        response = self.call('pending-challenges', {'category': 'doubles'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_released_challenges(self):
        response = self.call('released-challenges', {'play': 'play-9'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_manual_reviews(self):
        response = self.call('manual-reviews', {'category': 'doubles'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_unknown_certified_angle(self):
        self.rejected(409, 'confirm-angle', {'challenge': 'protest-1', 'take': 'bad', 'epoch': 1}, role='admin', code='need_alignment')

    def test_stale_challenge_worker_requires_new_angle(self):
        response = self.call('confirm-angle', {'challenge': 'protest-1', 'take': 'take-1', 'epoch': 1}, role='admin')
        self.assertEqual(response['pinned_take'], 'take-1')
        response = self.call('resync-camera', {'camera': 'cam-n', 'epoch': 1, 'baseline': 40, 'variance': 2}, role='operator')

        response = self.call('review-angles', {}, role='admin')
        self.assertEqual(response['manual'], ['protest-1'])
        response = self.call('manual-reviews', {'category': 'doubles'}, role='operator')
        self.assertEqual(response['count'], 1)
        response = self.call('revision-decisions', {'court': 'COURT7'}, role='operator')
        self.assertEqual(response['count'], 1)
