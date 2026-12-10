import importlib.resources
import importlib.util
import io
import logging
import os
import pathlib
import shutil
import ssl
import sys
import urllib.request
import zipfile

import certifi
from homeassistant import __main__ as ha_main

HACS_URL = "https://github.com/hacs/integration/releases/latest/download/hacs.zip"


def _install_hacs(config_dir):
    custom = os.path.join(config_dir, "custom_components")
    target = os.path.join(custom, "hacs")
    # HACS updates itself, and a restored backup may bring its own copy
    if os.path.exists(target):
        return
    staging = os.path.join(config_dir, "hacs.tmp")
    try:
        context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(HACS_URL, timeout=30, context=context) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))
        shutil.rmtree(staging, ignore_errors=True)
        archive.extractall(staging)
        os.makedirs(custom, exist_ok=True)
        os.rename(staging, target)
    except (OSError, zipfile.BadZipFile) as err:
        logging.warning("HACS download failed, retrying on next start: %s", err)


def _use_real_resource_paths():
    original = importlib.resources.files

    def files(anchor):
        name = anchor if isinstance(anchor, str) else anchor.__name__
        spec = importlib.util.find_spec(name)
        origin = spec.origin if spec else None
        # Chaquopy returns AssetPath, which pathlib rejects; extracted packages are real dirs
        if origin and os.path.isfile(origin):
            return pathlib.Path(os.path.dirname(origin))
        return original(anchor)

    importlib.resources.files = files


def run(config_dir):
    os.makedirs(config_dir, exist_ok=True)
    _use_real_resource_paths()
    _install_hacs(config_dir)
    # Appended so the copies bundled in the APK win
    prefix = os.path.join(config_dir, "deps")
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    site_packages = os.path.join(prefix, "lib", version, "site-packages")
    os.makedirs(site_packages, exist_ok=True)
    sys.path.append(site_packages)
    os.environ["ANDROID_PIP_PREFIX"] = prefix
    sys.argv = ["hass", "-c", config_dir]
    return ha_main.main()
