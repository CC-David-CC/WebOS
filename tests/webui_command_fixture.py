"""Load the actual broker and its helper without booting the WebUI CLI."""
from pathlib import Path
import runpy
import sys
from types import ModuleType
from unittest.mock import patch


def load_commands():
    package = Path(__file__).resolve().parents[1]/'apps/open-webui/backend/open_webui'
    webui = ModuleType('open_webui')
    webui.__path__ = [str(package)]
    with patch.dict(sys.modules, {'open_webui': webui}):
        # Never mix an installed command helper with this checkout.
        for key in ('open_webui.utils', 'open_webui.utils.webos_graphics', 'open_webui.utils.webos_craft'):
            sys.modules.pop(key, None)
        commands = runpy.run_path(str(package/'utils/webos_commands.py'))
        if Path(commands['graphics'].__file__).resolve() != package/'utils/webos_graphics.py':
            raise RuntimeError('Unexpected graphics helper')
        if Path(commands['craft'].__file__).resolve() != package/'utils/webos_craft.py':
            raise RuntimeError('Unexpected Craft helper')
        return commands
