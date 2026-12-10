import os
import sys

from homeassistant import __main__ as ha_main


def run(config_dir):
    os.makedirs(config_dir, exist_ok=True)
    # Appended so the copies bundled in the APK win
    prefix = os.path.join(config_dir, "deps")
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    site_packages = os.path.join(prefix, "lib", version, "site-packages")
    os.makedirs(site_packages, exist_ok=True)
    sys.path.append(site_packages)
    os.environ["ANDROID_PIP_PREFIX"] = prefix
    sys.argv = ["hass", "-c", config_dir]
    return ha_main.main()
