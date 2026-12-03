import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = {}
for fname in ("auth_locales_eu.json", "auth_locales_asia.json"):
    DATA.update(json.loads((ROOT / "scripts" / fname).read_text(encoding="utf-8")))

REQUIRED_IDS = [
    'id="auth-form-login"',
    'id="magicLoginForm"',
    'id="passwordLoginForm"',
    'id="auth-form-register"',
    'id="dashboard-logout"',
    'id="edit-profile-btn"',
    'id="export-all-data"',
    'id="delete-account-btn"',
    'id="change-password-form"',
    'id="edit-profile-form"',
]


def patch_auth(loc: str, d: dict):
    p = ROOT / loc / "auth.html"
    txt = p.read_text(encoding="utf-8")

    pairs = [
        ("<h1>Your acoustic evidence, <em>secured</em>.</h1>", f"<h1>{d['h1']}</h1>"),
        ("<p>One account to manage subscription, saved templates, and all your noise documentation records — with export history and tamper-evident timestamps.</p>", f"<p>{d['hero_p']}</p>"),
        ("<span>Already have an account?</span>", f"<span>{d['already']}</span>"),
        ('class="auth-brand-link">Sign in</a>', f'class="auth-brand-link">{d["signin"]}</a>'),
        ('aria-controls="auth-form-login">Sign in</button>', f'aria-controls="auth-form-login">{d["signin"]}</button>'),
        ('aria-controls="auth-form-register">Create account</button>', f'aria-controls="auth-form-register">{d["create_acct"]}</button>'),
        ('<label for="loginEmail">Email address</label>', f'<label for="loginEmail">{d["email"]}</label>'),
        ('<label for="loginPassword">Password</label>', f'<label for="loginPassword">{d["password"]}</label>'),
        ("<span>Sign in</span>", f"<span>{d['signin']}</span>"),
        ('data-switch-tab="register">No account yet? Create one free</a>', f'data-switch-tab="register">{d["no_acct"]}</a>'),
        ('<label for="registerName">Display name</label>', f'<label for="registerName">{d["name"]}</label>'),
        ('<label for="registerEmail">Email address</label>', f'<label for="registerEmail">{d["email"]}</label>'),
        ('<span class="field-hint">Use your checkout billing email for automatic plan detection</span>', f'<span class="field-hint">{d["email_hint"]}</span>'),
        ('<label for="registerPassword">Password</label>', f'<label for="registerPassword">{d["password"]}</label>'),
        ('<label for="registerConfirmPassword">Confirm password</label>', f'<label for="registerConfirmPassword">{d["confirm_pw"]}</label>'),
        ("<span>Create account</span>", f"<span>{d['create_acct']}</span>"),
        ('data-switch-tab="login">Already have an account? Sign in</a>', f'data-switch-tab="login">{d["already"]} {d["signin"]}</a>'),
        ('<span class="plan-name">Free</span>', f'<span class="plan-name">{d["free_tier"]}</span>'),
        ("Sign out\n", f"{d['signout']}\n"),
        ("Member since <span", f"{d['member_since']} <span"),
        ("Edit profile\n", f"{d['edit_profile']}\n"),
        ('<span class="dash-stat-label">Sessions recorded</span>', f'<span class="dash-stat-label">{d["stat_sess"]}</span>'),
        ('<span class="dash-stat-label">PDF/CSV exports</span>', f'<span class="dash-stat-label">{d["stat_exp"]}</span>'),
        ('<span class="dash-stat-label">Evidence photos</span>', f'<span class="dash-stat-label">{d["stat_photo"]}</span>'),
        ('<span class="dash-stat-label">Saved templates</span>', f'<span class="dash-stat-label">{d["stat_tpl"]}</span>'),
        ("Subscription\n", f"{d['sub_title']}\n"),
        ('<span class="dash-card-badge" data-subscription-badge>Free plan</span>', f'<span class="dash-card-badge" data-subscription-badge>{d["free_plan"]}</span>'),
        ('<p class="plan-tier">Free</p>', f'<p class="plan-tier">{d["free_tier"]}</p>'),
        ('<p class="plan-desc">Real-time dB meter, basic audio recording, manual screenshot, time &amp; location stamp</p>', f'<p class="plan-desc">{d["free_desc"]}</p>'),
        ("<p>Upgrade to unlock PDF evidence reports, premium templates, and metadata backup export.</p>", f"<p>{d['upsell_p']}</p>"),
        ("Upgrade to Pro\n", f"{d['upgrade_pro']}\n"),
        ("Active\n", f"{d['active']}\n"),
        ('<p class="prodactive-note">Manage or cancel your subscription through the receipt link emailed to you after purchase.</p>', f'<p class="prodactive-note">{d["prod_note"]}</p>'),
        ('>Contact support</a>', f'>{d["contact_sup"]}</a>'),
        ("Settings\n", f"{d['settings']}\n"),
        ("<strong>Change password</strong>", f"<strong>{d['chg_pw']}</strong>"),
        ("<span>Update your account password</span>", f"<span>{d['chg_pw_desc']}</span>"),
        ('data-open-panel="password">Update</button>', f'data-open-panel="password">{d["update"]}</button>'),
        ("<strong>Export all data</strong>", f"<strong>{d['exp_all']}</strong>"),
        ("<span>Download your records, templates, and account info as JSON</span>", f"<span>{d['exp_all_desc']}</span>"),
        ("Export\n", f"{d['export']}\n"),
        ("<strong>Delete account</strong>", f"<strong>{d['del_acct']}</strong>"),
        ("<span>Permanently remove your account and all local data</span>", f"<span>{d['del_acct_desc']}</span>"),
        ('id="delete-account-btn">Delete</button>', f'id="delete-account-btn">{d["delete"]}</button>'),
        ("Recent activity\n", f"{d['recent_act']}\n"),
        ('<span class="dash-card-badge">Local only</span>', f'<span class="dash-card-badge">{d["local_only"]}</span>'),
        ("<p>No sessions recorded yet. Open the recorder to start documenting noise events.</p>", f"<p>{d['no_sess']}</p>"),
        ('>Open recorder</a>', f'>{d["open_rec"]}</a>'),
        ("<h3>Change password</h3>", f"<h3>{d['chg_pw']}</h3>"),
        ('<label for="currentPassword">Current password</label>', f'<label for="currentPassword">{d["cur_pw"]}</label>'),
        ('<label for="newPassword">New password</label>', f'<label for="newPassword">{d["new_pw"]}</label>'),
        ('<label for="confirmNewPassword">Confirm new password</label>', f'<label for="confirmNewPassword">{d["conf_new_pw"]}</label>'),
        ("onclick=\"closePanel('password')\">Cancel</button>", f"onclick=\"closePanel('password')\">{d['cancel']}</button>"),
        ('<button type="submit" class="btn-primary">Save password</button>', f'<button type="submit" class="btn-primary">{d["save_pw"]}</button>'),
        ("<h3>Edit profile</h3>", f"<h3>{d['edit_profile']}</h3>"),
        ('<label for="editName">Display name</label>', f'<label for="editName">{d["name"]}</label>'),
        ("onclick=\"closePanel('profile')\">Cancel</button>", f"onclick=\"closePanel('profile')\">{d['cancel']}</button>"),
        ('<button type="submit" class="btn-primary">Save changes</button>', f'<button type="submit" class="btn-primary">{d["save_chg"]}</button>'),
    ]

    for old, new in pairs:
        if old in txt:
            txt = txt.replace(old, new)

    for req_id in REQUIRED_IDS:
        assert req_id in txt, f"{loc}/auth.html missing {req_id}"

    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    print(f"Patched {loc}/auth.html")


def main():
    for loc, d in DATA.items():
        patch_auth(loc, d)


if __name__ == "__main__":
    main()
