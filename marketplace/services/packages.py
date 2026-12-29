from .catalog import CATALOG, get_solution_by_slug

INSTALL = 85
BUNDLES = {
    'retail': ('Retail', 'Open a second branch', 'Two tills, two hardware kits and an onsite visit.',
               [('pos', 2, ['Gift Cards']), ('retail-hardware', 2, []), ('tech-clinics-onsite', 1, [])]),
    'education': ('Education', 'Run an online classroom', 'Manage courses, host materials and back up work.',
                  [('lms', 1, []), ('hosting-domain', 1, []), ('cloud-backup-failover', 1, [])]),
    'services': ('Professional services', 'Manage client projects', 'Follow up leads, plan work and invoice clients.',
                 [('crm', 1, []), ('project-management', 1, []), ('accounting-suite', 1, [])]),
    'small': ('Small business', 'Set up a small office', 'Equip a desk, share files and manage accounts.',
              [('it-office', 1, []), ('collaboration-tools', 1, []), ('accounting-suite', 1, [])]),
}


def build(key):
    return {slug: dict(tier=get_solution_by_slug(slug)['tiers'][0]['name'], qty=qty, addons=addons)
            for slug, qty, addons in BUNDLES[key][3]}


def period(item, tier):
    if item['suite'] == 'hardware' or (item['slug'] == 'tech-clinics-onsite' and tier == 'Clinic'):
        return 'once'
    return 'monthly'


for item in CATALOG:
    for tier in item['tiers']:
        tier['period'] = period(item, tier['name'])
