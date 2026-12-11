import unittest
from unittest.mock import Mock
from app import StellarApp


class PlaybackDetailsTests(unittest.TestCase):
    def setUp(self):
        self.app = Mock()
        self.app.play_events = [(1., 60, 90, {'name': 'A'}),
                                (3., 62, 90, {'name': 'B'})]

    def test_before_first_event(self):
        StellarApp._update_playback_details(self.app, 0.)
        self.app._show_star_details.assert_called_once_with(None, 'No star playing', None)

    def test_between_events(self):
        StellarApp._update_playback_details(self.app, 2.)
        self.app._show_star_details.assert_called_once_with({'name': 'A'}, 'No star playing', self.app.play_events[0])

    def test_exact_onset(self):
        StellarApp._update_playback_details(self.app, 3.)
        self.app._show_star_details.assert_called_once_with({'name': 'B'}, 'No star playing', self.app.play_events[1])

    def test_backward_seek(self):
        StellarApp._update_playback_details(self.app, 1.)
        self.app._show_star_details.assert_called_once_with({'name': 'A'}, 'No star playing', self.app.play_events[0])

    def test_empty_events(self):
        self.app.play_events = []
        StellarApp._update_playback_details(self.app, 5.)
        self.app._show_star_details.assert_called_once_with(None, 'No star playing', None)

    def test_name_and_properties(self):
        self.app.star_details.return_value = 'Canopus\nRA: 95.99°'
        StellarApp._show_star_details(self.app, {'name': 'Canopus'}, event=(0, 69, 90, {}))
        self.app.music_details.config.assert_called_once_with(text='MIDI note: 69 (A4)\nFrequency: 440.00 Hz\nMIDI velocity: 90')
        self.app.details_name.config.assert_called_once_with(text='Canopus')
        self.app.details.config.assert_called_once_with(text='RA: 95.99°')

    def test_unchanged_labels(self):
        self.app.star_details.return_value = 'A\nRA: 1°'
        self.app.details_name.cget.return_value = 'A'
        self.app.details.cget.return_value = 'RA: 1°'
        StellarApp._show_star_details(self.app, {'name': 'A'}, event=(0, 60, 90, {}))
        self.app.details_name.config.assert_not_called()
        self.app.details.config.assert_not_called()

    def test_clear_name(self):
        StellarApp._show_star_details(self.app, None, 'Click on a star to select it.')
        self.app.details_name.config.assert_called_once_with(text='No star selected')
        self.app.details.config.assert_called_once_with(text='RA: —\nDec: —\nMagnitude: —\nB−V: —')
        self.app.music_details.config.assert_called_once_with(text='MIDI note: —\nFrequency: —\nMIDI velocity: —')

    def test_manual_mapping(self):
        from stellar_lab.mapping import PITCH_OPTIONS, VELOCITY_OPTIONS, TIME_OPTIONS
        star = {'ra': 10., 'dec': 0., 'mag': 1.}
        self.app.star_details.return_value = 'A\nRA: 10°'
        self.app._bv_column.return_value = None
        self.app._mapping.return_value = (PITCH_OPTIONS[2], VELOCITY_OPTIONS[2], TIME_OPTIONS[0])
        StellarApp._show_star_details(self.app, star)
        self.app.music_details.config.assert_called_once_with(text='MIDI note: 60 (C4)\nFrequency: 261.63 Hz\nMIDI velocity: 90')
