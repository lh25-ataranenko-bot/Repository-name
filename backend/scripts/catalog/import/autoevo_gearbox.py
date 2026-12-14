"""Gearbox label and type from an autoevolution gearbox string; JUNK = words left out of a modification name."""
import re
def gearbox(g, fuel):
    if fuel == 'e': return 'Редуктор', 'e'
    if not g: return None
    n = num(r'(\d+)\s*-?\s*(?:speed|automatic|manual)', g, int) or num(r'(\d+)\s*speed', g, int)
    gl = g.lower()
    if 'ecvt' in gl or 'e-cvt' in gl: return 'e-CVT', 'c'
    if 'cvt' in gl or 'multitronic' in gl or 'xtronic' in gl or 'lineartronic' in gl: return 'CVT', 'c'
    if not n or n < 3 or n > 10: return None
    for k, lab in (('s tronic', 'S tronic'), ('s-tronic', 'S tronic'), ('dsg', 'DSG'), ('pdk', 'PDK'), ('dct', 'DCT'), ('dual', 'DCT'),
                   ('edc', 'EDC'), ('smg', 'Робот'), ('sequential', 'Робот'), ('robot', 'Робот'), ('amt', 'Робот'), ('speedshift', 'SSG')):
        if k in gl: return f'{lab}-{n}', 'r'
    if 'manual' in gl: return f'МКП-{n}', 'm'
    if 'automatic' in gl or 'tronic' in gl or 'tiptronic' in gl: return f'АКП-{n}', 'a'
    return None
JUNK = re.compile(r'^(POWERSHIFT|STEPTRONIC|TIPTRONIC|AUTOMATIC|S-?TRONIC|MULTITRONIC|X-?TRONIC|SPORTSHIFT|EASYTRONIC|SELESPEED|GEARTRONIC|GASOLINE|PETROL|DIESEL|ETHANOL|DUALOGIC|SENSODRIVE|DCS|EDC|EAT\d*|MT|AT|AMT|DSG|PDK|SMG|DCT|SPEEDSHIFT|TRONIC|SPORTMATIC|ENGINE|\d+(AT|MT|AMT|DCT|CVT|DSG|SMG|PDK|AMT)|CVT|ECVT|E-CVT|FWD|RWD|AWD|4WD|4X4|2WD|[VWLIHB]\d{1,2}|I\d|W\d+|BOXER|FLAT-?\d|\(.*|HP\)|\d+HP\)?|AUTOMATIC|MANUAL|\d+-SPEED)$', re.I)
