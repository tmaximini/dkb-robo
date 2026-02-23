"""Manual smoke test for captcha + DKB login. Run interactively."""
import sys
import getpass


def test_captcha_only():
    """Step 1: just solve the captcha, no login."""
    from dkb_robo.captcha import get_captcha_token

    print("Solving captcha (browser will open)...")
    token = get_captcha_token(headless=False, timeout=120)
    print(f"Got token: {token[:40]}...")
    return token


def test_full_login(captcha_token=None):
    """Step 2: full login with captcha token."""
    from dkb_robo import DKBRobo

    with DKBRobo(
        dkb_user=user,
        dkb_password=password,
        captcha_token=captcha_token,
        mfa_device=int(mfa_device),
    ) as dkb:
        print("\nLogin successful!")
        print(f"\nToken info: {dkb.wrapper.token_dic}")
        print(f"\nFound {len(dkb.account_dic)} accounts:")
        for key, acc in dkb.account_dic.items():
            print(f"  {key}: {acc}")


if __name__ == "__main__":
    # collect credentials FIRST, then solve captcha, so the token stays fresh
    user = input("DKB username: ")
    password = getpass.getpass("DKB password: ")
    mfa_device = input("MFA device number [1]: ") or "1"

    if "--login" in sys.argv:
        print("\nHave your phone ready! Open the DKB app now.")
        input("Press Enter when ready...")
        token = test_captcha_only()
        print("\nLogging in — confirm on your phone NOW...")
        test_full_login(captcha_token=token)
    else:
        test_captcha_only()
        print("\nCaptcha works! Re-run with --login to test full login.")
