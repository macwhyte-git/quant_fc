"""
Run the silver build

WHAT:
    A thin runner that rebuilds the silver layer and reports when it is
    done.

HOW:
    Imports build_silver() from the silver module and calls it. All the
    real work happens there.

WHY:
    Keeps scripts/ as simple entry points, with the logic living in the
    package where it can be reused and tested.

DEPENDENCIES:
    Third-party (installed with pip):
        - none imported here (sqlalchemy and psycopg are used inside
          build.py)
    Our own modules:
        - quant_fc.data.medallion.silver.build: provides build_silver()
    Built into Python (nothing to install):
        - print()
"""

# USES: our own module build.py (not a library, part of this project).
from quant_fc.data.medallion.silver.build import build_silver

# WHAT: Rebuild silver, then confirm.
# HOW:  build_silver() prints one line per SQL file as it finishes, and
#       returns the list of files. We only need the confirmation line.
# WHY:  If anything fails, build_silver() raises an error and the
#       confirmation never prints, so seeing it means the build committed.
# USES: print() (Python built-in).
build_silver()
print("Silver layer built.")