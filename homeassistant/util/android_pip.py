"""Install packages with pip inside the Android app process."""

import contextlib
import importlib
from importlib.metadata import PackageNotFoundError, distribution
import logging
import os
import threading

import certifi
from packaging.requirements import InvalidRequirement, Requirement

_LOGGER = logging.getLogger(__name__)
_LOCK = threading.Lock()

# Missing these must not stop the integration that lists them (cloud needs openai)
_OPTIONAL = {"openai"}


def install(package: str, upgrade: bool, timeout: int | None) -> bool:
    """Install a package into the app's private prefix."""
    prefix = os.environ["ANDROID_PIP_PREFIX"]
    try:
        name = Requirement(package).name
        installed = distribution(name)
    except InvalidRequirement:
        name, installed = package, None
    except PackageNotFoundError:
        installed = None

    # Copies inside the APK cannot be replaced
    if installed and not str(installed.locate_file("")).startswith(prefix):
        _LOGGER.warning("Using bundled %s instead of %s", installed.version, package)
        return True

    from pip._internal.cli import base_command  # noqa: PLC0415
    from pip._internal.cli.main import main  # noqa: PLC0415
    from pip._internal.commands import install as install_command  # noqa: PLC0415

    # pip's own logging setup would close Home Assistant's log handlers
    base_command.setup_logging = lambda *args, **kwargs: logging.INFO
    # Its import guard would break imports on Home Assistant's other threads
    install_command._prevent_further_imports = lambda **kwargs: contextlib.nullcontext()  # noqa: SLF001

    args = [
        "install",
        "--prefix",
        prefix,
        # Source builds need a compiler and a Python executable
        "--only-binary",
        ":all:",
        "--use-deprecated",
        "legacy-certs",
        "--cert",
        certifi.where(),
        "--no-cache-dir",
        "--disable-pip-version-check",
        "--progress-bar",
        "off",
        # Startup waits on installs, so give up early on a bad connection
        "--retries",
        "1",
        "--timeout",
        str(min(timeout or 15, 15)),
    ]
    if upgrade:
        args.append("--upgrade")
    with _LOCK:
        code = main([*args, package])
        # Flet is slower and only needed for wheels PyPI lacks
        if code != 0:
            code = main([*args, "--extra-index-url", "https://pypi.flet.dev", package])
    importlib.invalidate_caches()
    if code == 0:
        return True
    _LOGGER.error("Unable to install package %s", package)
    return name in _OPTIONAL
