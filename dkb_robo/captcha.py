"""Module for solving Friendly Captcha on DKB login page."""
import logging
import time

try:
    from seleniumbase import SB
except ImportError:
    SB = None

logger = logging.getLogger(__name__)

LOGIN_URL = "https://banking.dkb.de/login"

# JS that monkey-patches fetch() and XMLHttpRequest to capture the captcha redeem token
_INTERCEPT_JS = """
window._captchaRedeemToken = null;

// intercept fetch()
const _originalFetch = window.fetch;
window.fetch = async function(...args) {
    const response = await _originalFetch.apply(this, args);
    const url = typeof args[0] === 'string' ? args[0] : (args[0] && args[0].url) || '';
    if (url.includes('captcha/redeem')) {
        try {
            const clone = response.clone();
            const data = await clone.json();
            window._captchaRedeemToken = data.redeem_token || data.redeemToken || null;
        } catch(e) {}
    }
    return response;
};

// intercept XMLHttpRequest
const _originalXHROpen = XMLHttpRequest.prototype.open;
const _originalXHRSend = XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.open = function(method, url, ...rest) {
    this._url = url;
    return _originalXHROpen.call(this, method, url, ...rest);
};
XMLHttpRequest.prototype.send = function(...args) {
    if (this._url && this._url.includes('captcha/redeem')) {
        this.addEventListener('load', function() {
            try {
                const data = JSON.parse(this.responseText);
                window._captchaRedeemToken = data.redeem_token || data.redeemToken || null;
            } catch(e) {}
        });
    }
    return _originalXHRSend.apply(this, args);
};
"""

_POLL_JS = "window._captchaRedeemToken"


def get_captcha_token(timeout=60, headless=True):
    """Solve Friendly Captcha and return the redeem token.

    Requires seleniumbase to be installed (pip install dkb_robo[selenium]).

    Args:
        timeout: Maximum seconds to wait for captcha solution.
        headless: Run browser in headless mode.

    Returns:
        The captcha redeem token string.

    Raises:
        ImportError: If seleniumbase is not installed.
        Exception: If captcha solving fails or times out.
    """
    if SB is None:
        raise ImportError(
            "seleniumbase is required for captcha solving. "
            "Install it with: pip install dkb_robo[selenium]"
        )

    logger.info("Starting captcha solver (headless=%s, timeout=%s)", headless, timeout)

    with SB(uc=True, headless=headless) as sb:
        sb.activate_cdp_mode(LOGIN_URL)

        # inject fetch interceptor ASAP, before captcha can complete
        sb.cdp.evaluate(_INTERCEPT_JS)
        logger.debug("Injected fetch interceptor")

        time.sleep(2)

        # dismiss cookie banner if present
        _dismiss_cookie_banner(sb)

        # click the captcha checkbox
        try:
            sb.cdp.click(".frc-button")
            logger.debug("Clicked captcha checkbox")
        except Exception:
            logger.warning("Could not click captcha checkbox, it may auto-solve")

        # poll for the token (from interceptor or DOM fallback)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                token = sb.cdp.evaluate(_POLL_JS)
                if token:
                    logger.info("Got captcha redeem token")
                    return token
            except Exception as err:
                logger.debug("Polling error: %s", err)
            time.sleep(1)

    raise Exception(f"Captcha solving timed out after {timeout}s")


def _dismiss_cookie_banner(sb):
    """Try to dismiss the cookie consent banner."""
    selectors = [
        '[data-testid="uc-accept-all-button"]',
        "#uc-btn-accept-banner",
        'button[class*="accept"]',
    ]
    for selector in selectors:
        try:
            sb.cdp.click(selector)
            logger.debug("Dismissed cookie banner with: %s", selector)
            time.sleep(1)
            return
        except Exception:
            continue
    logger.debug("No cookie banner found or already dismissed")
