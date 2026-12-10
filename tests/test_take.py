from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('take-record', {'take': 'take-1'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'register-take', {'take': None, 'camera': 'cam-n', 'at_ms': 500, 'length_ms': 600, 'reported_shift': 40, 'quality': 72}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'take-record', {'take': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'register-take', {'take': 'take-1', 'camera': 'cam-n', 'at_ms': 500, 'length_ms': 600, 'reported_shift': 40, 'quality': 72}, role='operator', code='constraint')

    def test_angle_tiles(self):
        response = self.call('angle-tiles', {'camera': 'cam-n'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_takes_under_duration(self):
        response = self.call('takes-under-duration', {'camera': 'cam-n', 'max_ms': 600}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_deferred_tiles(self):
        response = self.call('deferred-tiles', {'court': 'COURT7'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_sharpest_tiles(self):
        response = self.call('sharpest-tiles', {'camera': 'cam-n', 'min_quality': 70}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_single_frame(self):
        self.rejected(409, 'register-take', {'take': 'short', 'camera': 'cam-n', 'at_ms': 500, 'length_ms': 30, 'reported_shift': 40, 'quality': 72}, role='operator', code='too_short')
