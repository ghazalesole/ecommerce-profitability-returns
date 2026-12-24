"""Small, dependency-free analysis of archived SQL and Excel summaries."""
from pathlib import Path
from csv import DictReader
from decimal import Decimal as D
import json

ROOT = Path(__file__).resolve().parents[1]
def read_table(name):
    with (ROOT / 'data' / (name + '.csv')).open(encoding='utf8', newline='') as f:
        return [{k: v if k in ('status','category','month') else D(v)
                 for k,v in row.items()} for row in DictReader(f)]

def tables():
    return {name:read_table(name) for name in ('monthly', 'annual', 'products', 'returns', 'overview', 'status')}

def matching_periods(t):
    """Reconstruct Jan–Jul 2025 from the annual pivot less five saved months."""
    annual = {int(r['year']): r for r in t['annual']}
    tail = [r for r in t['monthly'] if r['month'].startswith('2025-')]
    prior, current = {}, {}
    for field in ['sales','gross_profit']:
        prior[field] = annual[2025][field] - sum(r[field] for r in tail)
        current[field] = annual[2026][field]
    for row in [prior, current]:
        row['margin'] = row['gross_profit'] / row['sales']
    sales_effect = (current['sales']-prior['sales'])*prior['margin']
    margin_effect = current['sales']*(current['margin']-prior['margin'])
    return dict(prior=prior, current=current, sales_effect=sales_effect, margin_effect=margin_effect)

def compare(t, names):
    """Exclude the selected categories from the comparison group."""
    rows = [r for r in t['returns'] if r['category'] in names]
    if not rows or len(rows)!=len(set(names)):
        raise ValueError("Need categories in the archived return table")
    items = {r['status']:r['items'] for r in t['status']}
    returned = sum(r['returned_items'] for r in rows)
    kept = sum(r['completed_items'] for r in rows)
    exposure = sum(r['return_exposure'] for r in rows)
    n = returned + kept
    other_n = items['Returned'] + items['Complete'] - n
    rate, reference = returned/n, (items['Returned']-returned)/other_n
    return dict(returned=returned, delivered=n, rate=rate, other_returned=items['Returned']-returned,
                other_delivered=other_n, other_rate=reference, gap_pp=100*(rate-reference),
                exposure=exposure, exposure_share=exposure/t['overview'][0]['return_exposure'])

def evaluate(exposure, reduction=D('.05'), kept=D('.60'), cost=D('10000')):
    """Historical-period illustration. Inputs are fractions, dollars and dollars."""
    if not (0 <= reduction <= 1 and 0 <= kept <= 1 and cost >= 0 and exposure >= 0):
        raise ValueError("Expected fractions in [0,1] and nonnegative dollars")
    benefit = exposure * reduction * kept
    breakeven = cost / (exposure*kept) if kept and exposure else (None if cost else D(0))
    return dict(benefit=benefit, after_cost=benefit-cost, breakeven=breakeven)

def calculate():
    t = tables()
    pair = [r['category'] for r in t['products'][:2]]
    top = compare(t, pair)
    top['profit_share'] = sum(r['gross_profit'] for r in t['products'][:2])/t['overview'][0]['gross_profit']
    return dict(growth=matching_periods(t), top=top,
                store_case=evaluate(t['overview'][0]['return_exposure']),
                pair_case=evaluate(top['exposure']))

if __name__=='__main__':
    print(json.dumps(calculate(),default=float,indent=2))
