"""Unit tests for Windows SAPI voice selection and offline WAV fallback."""

from unittest import TestCase
from unittest.mock import Mock, patch

from collectiq.services import voice


class Speech(TestCase):
    def test_indian_english(self):
        speaker = Mock()
        voices = speaker.GetVoices.return_value
        voices.Count = 2
        us, india = Mock(), Mock()
        us.GetAttribute.return_value = "409"
        india.GetAttribute.return_value = "4009"
        voices.Item.side_effect = [us, india]
        self.assertEqual(voice.windows_voice("en", "Hello", speaker), "en_IN")
        self.assertIs(speaker.Voice, india)
        speaker.Speak.assert_called_once_with("Hello", 16)

    def test_no_voice(self):
        speaker = Mock()
        speaker.GetVoices.return_value.Count = 0
        with self.assertRaises(LookupError):
            voice.windows_voice("ta", "test", speaker)

    def test_fallback(self):
        audio = Mock(SND_MEMORY=4, SND_NODEFAULT=2)
        with patch("collectiq.services.voice.windows_voice", side_effect=LookupError):
            for trader, amount in [("A", 50000), ("B", 60000)]:
                text = voice.script("en", trader, amount, "2026-12-24", trader == "B", "Low")
                with patch("collectiq.services.voice.render", side_effect=AssertionError):
                    self.assertIn(
                        "Offline playback completed",
                        voice.play("en", text, "Windows", "", audio),
                    )
                self.assertTrue(audio.PlaySound.call_args.args[0].startswith(b"RIFF"))
