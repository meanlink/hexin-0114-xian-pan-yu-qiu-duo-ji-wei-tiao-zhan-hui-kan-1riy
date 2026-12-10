from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('camera-record', {'camera': 'cam-n'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'install-camera', {'camera': None, 'court': 'COURT7', 'side': 'line', 'baseline': 40, 'variance': 2}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'install-camera', {'camera': 'cam-n', 'court': 'COURT7', 'side': 'line', 'baseline': 40, 'variance': 2}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'camera-record', {'camera': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'install-camera', {'camera': 'cam-n', 'court': 'COURT7', 'side': 'line', 'baseline': 40, 'variance': 2}, role='admin', code='constraint')

    def test_court_angles(self):
        response = self.call('court-angles', {'court': 'COURT7'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_timing_quality(self):
        response = self.call('timing-quality', {'court': 'COURT7', 'max_variance': 5}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_unsteady_angles(self):
        response = self.call('unsteady-angles', {'court': 'COURT7', 'max_variance': 5}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_baseline_near(self):
        response = self.call('baseline-near', {'lower': 38, 'upper': 42}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_stale_calibration(self):
        self.rejected(409, 'resync-camera', {'camera': 'cam-n', 'epoch': 2, 'baseline': 42, 'variance': 3}, role='operator', code='stale_epoch')
