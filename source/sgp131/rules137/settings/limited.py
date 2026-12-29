"""The bridge imports only the three scene hooks and the final check."""
import re

EXPORTS={'ui_scene_init','ui_scene_main','ui_scene_exit','settings_final_check'}


def internalize(body):
    pattern=r'^(?:unsigned|int|void|(?:Ui|Settings|Guide)\w+) +\*?((?:ui_(?:bg|res|font)|settings|guide)_\w+)\s*\([^;{}]*?\)\s*([;{])'
    local={m[1] for m in re.finditer(pattern,body,re.M) if m[2]=='{'}-EXPORTS
    return re.sub(pattern,lambda m:('static __attribute__((unused)) ' if m[1] in local else '')+m[0],body,flags=re.M)
