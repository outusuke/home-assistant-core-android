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
        if origin and pathlib.Path(origin).is_file():
            return pathlib.Path(origin).parent
        return original(anchor)

    importlib.resources.files = files


def run(config_dir):
    pathlib.Path(config_dir).mkdir(parents=True, exist_ok=True)
    _use_real_resource_paths()
    # Appended so the copies bundled in the APK win
    prefix = pathlib.Path(config_dir) / "deps"
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    site_packages = prefix / "lib" / version / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    sys.path.append(str(site_packages))
    os.environ["ANDROID_PIP_PREFIX"] = str(prefix)
    sys.argv = ["hass", "-c", config_dir]
    return ha_main.main()
