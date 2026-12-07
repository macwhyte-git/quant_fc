"""
Run the silver checks

WHAT:
    A thin runner that runs every silver check and stops with an error
    message if any of them failed.

HOW:
    Imports run_checks() from the silver module and calls it. If it
    returns False, SystemExit ends the script with a non-zero exit code
    and a message. Otherwise it prints a confirmation.

WHY:
    Keeps scripts/ as simple entry points, with the logic living in the
    package. The non-zero exit code on failure means anything running this
    script automatically can tell that the checks failed.

DEPENDENCIES:
    Third-party (installed with pip):
        - none imported here (pandas, sqlalchemy and psycopg are used
          inside checks.py)
    Our own modules:
        - quant_fc.data.medallion.silver.checks: provides run_checks()
    Built into Python (nothing to install):
        - SystemExit, print()
"""

# USES: our own module checks.py (not a library, part of this project).
from quant_fc.data.medallion.silver.checks import run_checks

# WHAT: Run the checks and react to the result.
# HOW:  run_checks() prints one PASS or FAIL line per check and returns
#       True only if all passed.
# WHY:  Seeing the final line means every check passed. If any failed, the
#       FAIL blocks above it show which rows broke which rule.
# USES: SystemExit and print() (Python built-ins).
if not run_checks():
    raise SystemExit("Some silver checks failed.")

print("\nAll silver checks passed.")