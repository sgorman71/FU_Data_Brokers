"""Optional Massachusetts wording for the dashboard and its CLI subprocess."""

import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType


# https://malegislature.gov/Laws/GeneralLaws/PartIII/TitleI/Chapter214/Section1b
# This is a privacy right. The requested response time is voluntary.
LETTER = (
    "I live in Massachusetts. M.G.L. c. 214, § 1B protects my privacy against "
    "unreasonable, substantial or serious interference.\n\n"
    "In light of that protection and your published privacy commitments, please delete "
    "personal information linked to me, including derived, inferred or aggregated "
    "profiles that identify me. Please stop selling, licensing, sharing or distributing "
    "my information and using it for targeted advertising, behavioral profiling or "
    "commercial data enrichment. Where possible, pass this request on to your service "
    "providers and downstream recipients. I withdraw any consent you rely on for these activities.\n\n"
    "I would appreciate a written response within 30 days. If you retain any of my "
    "information, please explain what you keep, why and for how long."
)
FORM = (
    "I live in Massachusetts, where M.G.L. c. 214, § 1B protects personal privacy. "
    "Please delete my data and inferred profiles, stop selling or sharing them, "
    "and opt me out of targeted advertising and profiling."
)


def eligible(profile: dict | None) -> bool:
    return bool(profile and profile.get("place") == "us_other"
                and (profile.get("region") or "").strip().casefold() in {"ma", "massachusetts"})


@contextmanager
def applied(tracker: ModuleType | None, enabled: bool):
    """Scope the template override to one locked dashboard operation or one CLI run."""
    if not enabled or tracker is None:
        yield
        return

    templates = tracker.templates
    first_letter, form_text = templates.first_letter, templates.form_text
    generic = tracker.laws.request_text("us_other")

    def letter(profile, broker, law, ref, everything=None):
        subject, body = first_letter(profile, broker, law, ref, everything)
        # Keep account, telecom and broker-specific instructions intact.
        if everything is None and law == "us_other" and eligible(profile):
            body = body.replace("\n\n" + generic + "\n\n", "\n\n" + LETTER + "\n\n", 1)
        return subject, body

    def form(profile, law, ref, key=""):
        body = form_text(profile, law, ref, key)
        if law == "us_other" and eligible(profile) and not key.startswith(("app-", "tel-")) and body.startswith(generic):
            return FORM + body[len(generic):]
        return body

    templates.first_letter, templates.form_text = letter, form
    try:
        yield
    finally:
        templates.first_letter, templates.form_text = first_letter, form_text


if __name__ == "__main__":
    # The service sets cwd to its checkout and passes the original CLI arguments.
    sys.path.insert(0, str(Path.cwd() / "src"))
    from fuck_data_brokers import main, tracker

    with applied(tracker, True):
        sys.exit(main())
