from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('court-record', {'court': 'COURT7'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'open-court', {'court': None, 'league': 'winter', 'max_gap': 18, 'frame_ms': 20}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'open-court', {'court': 'COURT7', 'league': 'winter', 'max_gap': 18, 'frame_ms': 20}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'court-record', {'court': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'open-court', {'court': 'COURT7', 'league': 'winter', 'max_gap': 18, 'frame_ms': 20}, role='admin', code='constraint')

    def test_league_courts(self):
        response = self.call('league-courts', {'league': 'winter'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_fast_courts(self):
        response = self.call('fast-courts', {'frame_ms': 20}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_flexible_courts(self):
        response = self.call('flexible-courts', {'max_gap': 15}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_paused_courts(self):
        response = self.call('paused-courts', {'league': 'winter'}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_reject_frame_overshoot(self):
        self.rejected(409, 'retune-replay', {'court': 'COURT7', 'max_gap': 21, 'revision': 1}, role='admin', code='frame_too_coarse')
