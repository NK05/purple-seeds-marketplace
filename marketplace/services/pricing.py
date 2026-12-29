"""Whole USD amounts for the sample catalogue."""


def compute_quote(solution, tier_name, addon_names, qty):
    tier = next(t for t in solution['tiers'] if t['name'] == tier_name)
    charges = []
    extras = [a for a in solution['addons'] if a['name'] in addon_names]
    for item in [tier, *extras]:
        count = 1 if item.get('flat') else qty
        charges.append(dict(name=item['name'], unit=item['unit'], qty=count,
                            period=item['period'], price=item['price'], amount=count * item['price']))
    once = sum(c['amount'] for c in charges if c['period'] == 'once')
    monthly = sum(c['amount'] for c in charges if c['period'] == 'monthly')
    return dict(charges=charges, once=once, monthly=monthly, total=once + monthly)
