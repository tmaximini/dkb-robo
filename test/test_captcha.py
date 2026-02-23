# -*- coding: utf-8 -*-
"""unittests for dkb_robo.captcha"""
import sys
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, ".")
sys.path.insert(0, "..")
from dkb_robo.captcha import get_captcha_token, _dismiss_cookie_banner


class TestGetCaptchaToken(unittest.TestCase):
    """test class for get_captcha_token"""

    @patch("dkb_robo.captcha.time")
    @patch("dkb_robo.captcha.SB")
    def test_001_success(self, mock_sb_cls, mock_time):
        """test successful captcha token retrieval"""
        mock_time.time.side_effect = [0, 0]
        mock_sb = MagicMock()
        mock_sb_cls.return_value.__enter__ = MagicMock(return_value=mock_sb)
        mock_sb_cls.return_value.__exit__ = MagicMock(return_value=False)

        # first evaluate call = inject JS, second = poll returns token
        mock_sb.cdp.evaluate.side_effect = [None, "test_redeem_token"]

        result = get_captcha_token(timeout=10, headless=True)
        self.assertEqual("test_redeem_token", result)
        mock_sb_cls.assert_called_once_with(uc=True, headless=True)

    @patch("dkb_robo.captcha.time")
    @patch("dkb_robo.captcha.SB")
    def test_002_timeout(self, mock_sb_cls, mock_time):
        """test captcha solving timeout"""
        mock_time.time.side_effect = [0, 100]
        mock_sb = MagicMock()
        mock_sb_cls.return_value.__enter__ = MagicMock(return_value=mock_sb)
        mock_sb_cls.return_value.__exit__ = MagicMock(return_value=False)

        # inject JS returns None, poll returns None (no token)
        mock_sb.cdp.evaluate.return_value = None

        with self.assertRaises(Exception) as err:
            get_captcha_token(timeout=10, headless=True)
        self.assertIn("timed out", str(err.exception))

    @patch("dkb_robo.captcha.time")
    @patch("dkb_robo.captcha.SB")
    def test_003_headless_false(self, mock_sb_cls, mock_time):
        """test headless=False passed through"""
        mock_time.time.side_effect = [0, 0]
        mock_sb = MagicMock()
        mock_sb_cls.return_value.__enter__ = MagicMock(return_value=mock_sb)
        mock_sb_cls.return_value.__exit__ = MagicMock(return_value=False)

        mock_sb.cdp.evaluate.side_effect = [None, "tok"]

        get_captcha_token(headless=False)
        mock_sb_cls.assert_called_once_with(uc=True, headless=False)

    @patch("dkb_robo.captcha.SB", None)
    def test_004_import_error(self):
        """test ImportError when seleniumbase not installed"""
        with self.assertRaises(ImportError) as err:
            get_captcha_token()
        self.assertIn("seleniumbase", str(err.exception))


class TestDismissCookieBanner(unittest.TestCase):
    """test class for _dismiss_cookie_banner"""

    def test_001_first_selector_works(self):
        """test cookie banner dismissed with first selector"""
        mock_sb = MagicMock()
        mock_sb.cdp.click.return_value = None
        _dismiss_cookie_banner(mock_sb)
        mock_sb.cdp.click.assert_called_once_with(
            '[data-testid="uc-accept-all-button"]'
        )

    def test_002_fallback_selector(self):
        """test cookie banner dismissed with fallback selector"""
        mock_sb = MagicMock()
        mock_sb.cdp.click.side_effect = [Exception("not found"), None]
        _dismiss_cookie_banner(mock_sb)
        self.assertEqual(2, mock_sb.cdp.click.call_count)

    def test_003_no_banner(self):
        """test no cookie banner present"""
        mock_sb = MagicMock()
        mock_sb.cdp.click.side_effect = Exception("not found")
        _dismiss_cookie_banner(mock_sb)
        self.assertEqual(3, mock_sb.cdp.click.call_count)


if __name__ == "__main__":
    unittest.main()
