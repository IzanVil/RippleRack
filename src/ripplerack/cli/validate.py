from __future__ import annotations

from ripplerack.cli.common import DatacenterFile, load_or_fail
from ripplerack.display import print_validation


def validate(file: DatacenterFile) -> None:
    """Validate a datacenter file and print a summary."""
    print_validation(load_or_fail(file, command="validate"))
