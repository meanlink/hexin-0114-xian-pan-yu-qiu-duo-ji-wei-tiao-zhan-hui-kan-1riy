from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('play-record', {'play': 'play-9'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'enter-play', {'play': None, 'court': 'COURT7', 'estimated': 550, 'margin': 30, 'umpire': 'Lin'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'play-record', {'play': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'enter-play', {'play': 'play-9', 'court': 'COURT7', 'estimated': 550, 'margin': 30, 'umpire': 'Lin'}, role='operator', code='constraint')

    def test_court_plays(self):
        response = self.call('court-plays', {'court': 'COURT7'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_umpire_log(self):
        response = self.call('umpire-log', {'umpire': 'Lin'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_estimate_window(self):
        response = self.call('estimate-window', {'court': 'COURT7', 'start': 500, 'end': 550}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_locked_plays(self):
        response = self.call('locked-plays', {'court': 'COURT7'}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_replay_uses_boundary_uncertainty(self):
        response = self.call('find-replay', {'play': 'play-9'}, role='viewer')
        self.assertEqual(response['protocol'], 1)
        self.assertEqual(response['reason'], 'aligned')
