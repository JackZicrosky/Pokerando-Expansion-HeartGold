# The field menu being opened with the cursor (run in the folder of screens.json, after dexres.py): the game lights the chosen icon
# and puts up the upper screen's strip in a frame in which picture 26's page can't be recognised yet (the game's main loop is still
# in the opening). The closed menu's page (25) gets the rule for the chosen button's colours, told by the game's red in its palette
# row. (The other buttons' outlines, the window's border and the strip's first line: MenuRed, rhtheme/rh_theme_code.c)
import json
D = json.load(open('screens.json'))
a, b = D['25_field_menu.png'], D['26_field_menu_cursor.png']
lit = [r for r in b['rules'] if r[3] == 19004]
assert len(lit) == 1
a['rules'] = [r for r in a['rules'] if r[3] != 19004] + lit
json.dump(D, open('screens.json', 'w'))
print('rules', a['rules'])
