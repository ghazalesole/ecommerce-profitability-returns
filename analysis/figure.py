"""Render the README decision graphic. Runs with the Python standard library."""
from metrics import calculate, ROOT

data = calculate()
def mark(value):
    return round(260 + 48 * float(value), 1)
parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="360" viewBox="0 0 1080 360" role="img" aria-labelledby="title note">
<title id="title">Break-even reduction in returned profit exposure</title>
<desc id="note">The illustrative 5 percent reduction covers an all-store program but falls short for outerwear and jeans alone.</desc>
<rect width="1080" height="360" rx="16" fill="#f7f7f2"/>
<g font-family="Arial, sans-serif" fill="#122E36">
<text x="36" y="44" font-size="14" font-weight="bold" letter-spacing="2" fill="#087764">PILOT ECONOMICS    /    ILLUSTRATIVE SCENARIO</text>
<text x="36" y="87" font-size="30" font-weight="bold">How much exposure must the program prevent?</text>
''']
for tick in [0,5,10,15]:
    x = mark(tick)
    parts.append(f'<path d="M{x} 139 V260" stroke="#c7d1cf" stroke-width="1.5"/>')
    parts.append(f'<text x="{x}" y="285" text-anchor="middle" font-size="16" fill="#53686a">{tick}%</text>')
for key,label,y,color in [('store_case','All categories',168,'#087764'),('pair_case','Outerwear + Jeans',229,'#ad5131')]:
    rate = data[key]['breakeven']*100
    x = mark(rate)
    parts.append(f'<text x="36" y="{y+6}" font-weight="bold" font-size="19">{label}</text>')
    parts.append(f'<rect x="260" y="{y-11}" width="{x-260:.1f}" height="22" rx="5" fill="{color}"/>')
    parts.append(f'<text x="{x+11}" y="{y+7}" font-size="19" font-weight="bold" fill="{color}">{rate:.2f}%</text>')
x=mark(5)
parts.append(f'''<path d="M{x} 139 V260" stroke="#122e36" stroke-width="2" stroke-dasharray="6 3"/>
<text x="{x}" y="128" font-size="16" text-anchor="middle" font-weight="bold">5% assumed</text>
<text x="36" y="331" font-size="17" fill="#496269">$10,000 cost   ·   60% of prevented exposure retained as profit   ·   February 2019 – July 2026 exposure base</text>
</g></svg>''')
(ROOT / "docs" / "break_even.svg").write_text("\n".join(parts),encoding="utf-8")
