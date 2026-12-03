import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import types

root=Path.cwd()
project=root.name
sys.path.insert(0, str(root/'src'))
source='src/'+project+('/subsetter.py' if project=='cnfont' else '/engine.py')
original=subprocess.check_output(['git','show','HEAD:'+source], cwd=root).decode()
module=types.ModuleType(project+'._round17_original')
module.__package__=project
exec(compile(original, 'HEAD:'+source, 'exec'), module.__dict__)
if project=='md2gzh':
    from md2gzh.engine import render_markdown
    value='before \x02wzxhzdk:0\x03 after\n\n~~~text\n\x02literal\x03\n~~~'
    old=module.render_markdown(value)
    new=render_markdown(value)
    assert '\x02' not in old and '\x03' not in old
    assert '\x02wzxhzdk:0\x03' in new and '\x02literal\x03' in new
    result=dict(probe='Python-Markdown caller STX/ETX sentinel preservation', baseline='silently strips caller marker code points', fixed='preserves prose and fenced-code markers', reproduced=True)
else:
    spec=importlib.util.spec_from_file_location('fixture_builder',root/'tests/conftest.py')
    fixture=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    from cnfont.subsetter import load_font
    from cnfont.errors import CnfontError
    scratch=root/'.round17-tmp/resume3/red-probe'
    scratch.mkdir(parents=True,exist_ok=True)
    target=fixture.build_font(scratch/'target.ttf')
    link=scratch/'link.ttf'
    if link.is_symlink(): link.unlink()
    link.symlink_to(target)
    with module.load_font(link) as font:
        assert font.getGlyphOrder()
    try:
        load_font(link)
    except CnfontError:
        pass
    else:
        raise AssertionError('symlink was followed')
    result=dict(probe='Font dependency input no-follow boundary',baseline='follows font symlink',fixed='rejects explicit symlink; O_NOFOLLOW race regression is in full suite',reproduced=True)
(root/'tools/round17-red-probe.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
