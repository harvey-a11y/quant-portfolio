"""Keep the two dependency manifests from disagreeing where they overlap.

CI installs from requirements-ci.txt (the offline-testable subset) while a
reader installs from requirements.txt. If the two ever disagree on a version
range, CI is validating an environment nobody actually gets.

Only one direction is enforced, because the checks below iterate over
requirements-ci.txt: every package listed there must also be in
requirements.txt with a byte-identical specifier, or be a declared CI-only
tool. A package added to requirements.txt alone is NOT detected, and that is
deliberate -- requirements-ci.txt is a chosen subset, so "in the main manifest,
absent from CI" is the normal state for every network, Earth Engine and
notebook package. Enforcing that direction would need a main-only allowlist
that has to be edited on each new dependency, which is brittle for no gain.
The cost of the gap is real and worth stating: a bound that exists only in
requirements.txt is never resolved or installed by CI, so nothing here tests
it.

Standard library only, on purpose: parsing a dozen requirement lines does not
justify importing 'packaging', which this repo does not declare as a
dependency.
"""

import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIREMENTS = os.path.join(ROOT, "requirements.txt")
REQUIREMENTS_CI = os.path.join(ROOT, "requirements-ci.txt")

# Tools CI needs that a reader of the notebooks does not. Kept explicit (and
# asserted below) so a new CI-only package cannot appear without a decision.
CI_ONLY = {"ruff"}

_SPEC_START = re.compile(r"[<>=!~]")


def _normalise(name):
    """PEP 503 name normalisation: 'scikit_learn' -> 'scikit-learn'."""
    return re.sub(r"[-_.]+", "-", name.strip()).lower()


def _parse(path):
    """Map normalised package name -> (name as written, specifier string).

    Blank lines and whole-line comments are skipped. The specifier is kept as
    the raw text after the package name so it can be compared byte for byte.
    """
    reqs = {}
    with open(path, encoding="utf-8") as handle:
        for lineno, raw in enumerate(handle, start=1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            match = _SPEC_START.search(line)
            name = line[: match.start()] if match else line
            spec = line[match.start():] if match else ""
            key = _normalise(name)
            assert key not in reqs, (
                f"{os.path.basename(path)} line {lineno}: duplicate "
                f"requirement for '{name.strip()}'"
            )
            reqs[key] = (name.strip(), spec)
    return reqs


@pytest.fixture(scope="module")
def manifests():
    return _parse(REQUIREMENTS), _parse(REQUIREMENTS_CI)


def test_both_manifests_parse_to_something(manifests):
    main, ci = manifests
    assert main, "requirements.txt parsed to zero requirements"
    assert ci, "requirements-ci.txt parsed to zero requirements"


def test_ci_specifiers_are_identical_to_requirements(manifests):
    main, ci = manifests
    for key, (name, spec) in sorted(ci.items()):
        if key in CI_ONLY:
            continue
        assert key in main, (
            f"{name}: requirements-ci.txt pins '{name}{spec}' but the package "
            f"is missing from requirements.txt, so CI would validate "
            f"something no reader installs"
        )
        main_name, main_spec = main[key]
        assert spec == main_spec, (
            f"{name}: requirements-ci.txt says '{name}{spec}' but "
            f"requirements.txt says '{main_name}{main_spec}'; the two "
            f"manifests must carry byte-identical specifiers"
        )


def test_ci_only_allowlist_is_exactly_what_it_claims(manifests):
    main, ci = manifests
    ci_only_in_practice = set(ci) - set(main)
    assert ci_only_in_practice == CI_ONLY, (
        f"packages present only in requirements-ci.txt are "
        f"{sorted(ci_only_in_practice)}, but the allowlist is "
        f"{sorted(CI_ONLY)}; either add the package to requirements.txt or "
        f"add it to CI_ONLY deliberately"
    )
    for key in sorted(CI_ONLY):
        assert key in ci, (
            f"'{key}' is allowlisted as CI-only but is not in "
            f"requirements-ci.txt at all"
        )
        assert key not in main, (
            f"'{key}' is allowlisted as CI-only but now appears in "
            f"requirements.txt; drop it from CI_ONLY"
        )
