import os
import sys

from homeassistant import __main__ as ha_main


def run(config_dir):
    os.makedirs(config_dir, exist_ok=True)
    # No pip subprocess on Android, so integration requirements must ship in the APK
    sys.argv = ["hass", "-c", config_dir, "--skip-pip"]
    return ha_main.main()
