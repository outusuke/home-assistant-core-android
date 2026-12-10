import importlib.resources
import importlib.util
import os
import pathlib
import sys

from homeassistant import __main__ as ha_main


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
    # Appended so the copies bundled in the APK win
    prefix = os.path.join(config_dir, "deps")
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    site_packages = os.path.join(prefix, "lib", version, "site-packages")
    os.makedirs(site_packages, exist_ok=True)
    sys.path.append(site_packages)
    os.environ["ANDROID_PIP_PREFIX"] = prefix
    sys.argv = ["hass", "-c", config_dir]
    return ha_main.main()
