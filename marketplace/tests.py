from django.test import Client, TestCase
from .services.catalog import CATALOG


class MarketplaceTests(TestCase):
    def submit(self, url, data=None):
        return self.client.post(url, {'revision': self.client.session.get('revision', ''), **(data or {})})

    def add(self, slug='pos', tier='Counter', qty=1, addons=()):
        return self.submit(f'/configure/{slug}/', dict(tier=tier, qty=qty, addons=addons))

    def test_catalogue(self):
        self.assertEqual(len(CATALOG), 17)
        for product in CATALOG:
            url = '/configure/' + product['slug'] + '/'
            self.assertEqual(self.client.get(url).status_code, 200)
            for tier in product['tiers']:
                self.add(product['slug'], tier['name'], 2, [a['name'] for a in product['addons']])
                line = self.client.get('/estimate/').context['lines'][-1]
                self.assertEqual(line['total'], 2 * tier['price'] + sum(a['price'] * (1 if a['flat'] else 2) for a in product['addons']))

    def test_invalid(self):
        for data in [dict(qty=0), dict(qty=100), dict(tier=''), dict(addons=['unknown'])]:
            self.assertTrue(self.add(**data).context['form'].errors)
        self.assertNotIn('basket', self.client.session)
        self.assertEqual(self.client.get('/configure/missing/').status_code, 404)

    def test_retail(self):
        self.add(qty=2, addons=['Gift Cards'])
        self.add('retail-hardware', qty=2)
        self.add('tech-clinics-onsite', 'Clinic')
        self.assertEqual(self.client.get('/estimate/').context['total'], 748)
        self.add(qty=2)
        self.assertEqual(self.client.get('/estimate/').context['total'], 718)
        self.submit('/remove/retail-hardware/')
        self.assertEqual(self.client.get('/estimate/').context['total'], 198)

    def test_save(self):
        self.add()
        data = {'revision': self.client.session['revision']}
        self.add(qty=2)
        self.submit('/save/', data)
        self.assertNotIn('records', self.client.session)
        data['revision'] = self.client.session['revision']
        for _ in range(2):
            self.submit('/save/', data)
        self.assertEqual(len(self.client.session['records']), 1)
        self.assertContains(self.client.get('/requests/'), '$78')
        self.assertNotContains(Client().get('/requests/'), '$78')

    def test_search(self):
        self.assertContains(self.client.get('/?q=barcode&suite=hardware'), 'Retail Hardware')
        self.assertContains(self.client.get('/?q=xyz999'), 'Clear filters')
        self.assertEqual(self.client.get('/save/').status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post('/save/').status_code, 403)

    def test_bundles(self):
        for key, total in [('retail', 748), ('education', 169), ('services', 158), ('small', 324)]:
            client = Client()
            client.post('/bundle/' + key + '/', {'revision': ''})
            result = client.get('/estimate/').context
            self.assertEqual(result['total'], total)
            self.assertEqual(len(result['lines']), 3)

    def test_costs(self):
        self.submit('/bundle/retail/')
        self.submit('/install/', {'include': 'yes'})
        data = self.client.get('/estimate/').context
        self.assertEqual([data[k] for k in ('monthly', 'once', 'install', 'total')], [108, 640, 85, 833])
        self.add(qty=2)
        self.submit('/bundle/retail/')
        self.assertEqual(self.client.get('/estimate/').context['total'], 803)
        self.submit('/install/')
        self.assertEqual(self.client.get('/estimate/').context['total'], 718)

    def test_supplier(self):
        from django.contrib.auth.models import User
        from .models import Request
        self.add()
        self.submit('/save/', {'revision': self.client.session['revision']})
        record = Request.objects.get()
        path = f'/supplier/{record.pk}/'
        support = f'/requests/{record.pk}/support/'
        pdf = f'/requests/{record.pk}/pdf/'
        outsider = Client()
        self.assertEqual(outsider.get(pdf).status_code, 404)
        self.assertTrue(self.client.get(pdf).content.startswith(b'%PDF'))
        self.assertEqual(self.submit(path, {'stage': 0}).status_code, 302)
        self.submit(support)
        staff = Client()
        staff.force_login(User.objects.create_user('operator', is_staff=True))
        for stage in range(4):
            for _ in range(2):
                staff.post(path, {'stage': stage, 'version': stage})
            record.refresh_from_db()
            self.assertEqual(record.stage, stage + 1)
        outsider.post(support)
        record.refresh_from_db()
        self.assertEqual(record.stage, 4)
        self.submit(support, dict(priority='Urgent', issue='Scanner', version=4))
        self.assertContains(staff.get('/supplier/'), 'Support requested')
        staff.post(path, dict(stage=5, version=5, action='assign'))
        staff.post(path, dict(stage=5, version=6, note='Reconnected'))
        record.refresh_from_db()
        self.assertEqual(record.stage, 4)

    def test_full_pdf(self):
        for item in CATALOG:
            self.add(item['slug'], item['tiers'][-1]['name'], 99, [a['name'] for a in item['addons']])
        self.submit('/save/', {'revision': self.client.session['revision']})
        ref = self.client.session['records'][0]
        self.assertTrue(self.client.get(f'/requests/{ref}/pdf/').content.startswith(b'%PDF'))

    def test_features_and_search(self):
        for item in CATALOG:
            for plan in item['tiers']:
                self.assertTrue(plan['unit'])
                self.assertTrue(set(plan['includes']) <= set(item['features']))
            for extra in item['addons'] + item['tiers']:
                self.assertContains(self.client.get('/', {'q': extra['name']}), '/configure/' + item['slug'] + '/')

    def test_revision(self):
        from django.contrib.auth.models import User
        from .models import Request
        self.submit('/bundle/retail/')
        def save():
            self.submit('/save/', {'revision': self.client.session['revision']})
        save()
        staff = Client()
        staff.force_login(User.objects.create_user('staff', is_staff=True))
        r = Request.objects.get()
        path = f'/supplier/{r.pk}/'
        staff.post(path, dict(stage=0, version=0, action='note', note='internal only'))
        self.assertNotContains(self.client.get('/requests/'), 'internal only')
        staff.post(path, dict(stage=0, version=1))
        staff.post(path, dict(stage=1, version=2, action='revise', note='Remove gift cards'))
        self.assertContains(self.client.get('/requests/'), 'Remove gift cards')
        self.submit(f'/requests/{r.pk}/revise/')
        self.add(qty=2)
        save()
        r.refresh_from_db()
        self.assertEqual(r.stage, 8)
        self.assertEqual(r.snapshot['total'], 748)
        new = Request.objects.get(previous=r.number)
        self.assertEqual(new.snapshot['total'], 718)
        path = f'/supplier/{new.pk}/'
        staff.post(path, dict(stage=0, version=0))
        staff.post(path, dict(stage=1, version=1, action='reject', note='Out of stock'))
        self.assertContains(staff.get('/supplier/', dict(q=new.number, status='7')), new.number)
        self.assertContains(staff.get(f'/supplier/detail/{new.pk}/'), 'Out of stock')
        self.assertNotContains(staff.get('/supplier/', dict(q='nonexistent')), new.number)

    def test_ticket_owner(self):
        from django.contrib.auth.models import User
        from .models import Request
        r = Request.objects.create(stage=5, ticket=dict(owner='alex'), snapshot={}, revision='ticket')
        other = Client()
        other.force_login(User.objects.create_user('other', is_staff=True))
        other.post(f'/supplier/{r.pk}/', dict(stage=5, version=0, note='Done'))
        r.refresh_from_db()
        self.assertEqual(r.stage, 5)

    def test_replace_entire_revision(self):
        from .models import Request
        self.submit('/bundle/retail/')
        self.submit('/save/', dict(revision=self.client.session['revision'], company='Tariro Studio'))
        old = Request.objects.get()
        old.stage = 6
        old.save()
        self.submit(f'/requests/{old.pk}/revise/')
        for slug in list(self.client.session['basket']):
            self.submit(f'/remove/{slug}/')
        self.assertContains(self.client.get('/estimate/'), 'Cancel revision')
        self.submit('/bundle/education/')
        self.submit('/save/', dict(revision=self.client.session['revision']))
        old.refresh_from_db()
        new = Request.objects.get(previous=old.number)
        self.assertEqual((old.stage, old.snapshot['total'], new.snapshot['total']), (8,748,169))
        self.assertEqual(new.company, old.company)
        self.assertTrue(self.client.get(f'/requests/{new.pk}/pdf/').content.startswith(b'%PDF'))

    def test_cancel_revision(self):
        from .models import Request
        self.add()
        self.submit('/save/', dict(revision=self.client.session['revision']))
        r = Request.objects.get()
        Request.objects.update(stage=6)
        self.submit(f'/requests/{r.pk}/revise/')
        self.submit('/cancel-revision/', dict(revision=self.client.session['revision']))
        self.assertNotIn('prior', self.client.session)
        self.assertEqual(Request.objects.get().stage,6)

    def test_bundle_conflicts(self):
        for choice,total in [('keep',679), ('apply',748)]:
            self.client = Client()
            self.add()
            response = self.submit('/bundle/retail/')
            self.assertContains(response,'Which setup')
            self.assertEqual(len(self.client.session['basket']),1)
            self.submit('/bundle/retail/', dict(choice=choice,revision='old'))
            self.assertEqual(len(self.client.session['basket']),1)
            self.submit('/bundle/retail/', dict(choice=choice,revision=self.client.session['revision']))
            self.assertEqual(self.client.get('/estimate/').context['total'],total)

    def test_mixed_periods(self):
        self.add('hosting-domain','Launch',2,['Migration Support'])
        self.add('security-systems','Monitor',2,['24/7 Monitoring'])
        result = self.client.get('/estimate/').context
        self.assertEqual((result['once'],result['monthly'],result['total']),(655,160,815))
        self.assertContains(self.client.get('/estimate/'),'1 project')

    def test_queue_and_tour(self):
        from django.contrib.auth.models import User
        from .models import Request
        self.add()
        for n in range(10):
            Request.objects.create(revision=str(n), company='Private demo', snapshot={'total':n})
        for step, amount in [(1,833),(2,803),(3,803),(4,803)]:
            response = self.client.get('/supplier/demo/',dict(step=step))
            self.assertContains(response, f'${amount}')
            self.assertNotContains(response,'Private demo')
        self.assertEqual(self.client.session['basket']['pos']['qty'],1)
        r = Request.objects.first()
        self.assertEqual(self.client.get(f'/supplier/detail/{r.pk}/').status_code,302)
        self.client.force_login(User.objects.create_user('queue',is_staff=True))
        self.assertEqual(len(self.client.get('/supplier/').context['page']),8)
        self.assertEqual(len(self.client.get('/supplier/?page=2').context['page']),2)
        self.assertContains(self.client.get('/supplier/',dict(q=r.number)),r.number)

    def test_business_persists_and_resets(self):
        from .models import Request
        self.submit('/bundle/education/')
        self.submit('/company/', {'company':'Chiedza Academy'})
        self.submit('/install/', {'include':'yes'})
        self.assertEqual(self.client.get('/estimate/').context['total'],254)
        self.add()
        self.submit('/remove/pos/')
        self.assertEqual(self.client.session['company'],'Chiedza Academy')
        self.submit('/save/')
        self.assertEqual(Request.objects.get().company, 'Chiedza Academy')
        self.assertNotIn('company',self.client.session)

    def test_outdated_forms(self):
        self.add()
        stale = self.client.session['revision']
        self.add(tier='Omni', qty=4)
        current = self.client.session['revision']
        for url in ['/remove/pos/','/configure/pos/','/bundle/retail/','/install/',
                    '/company/','/save/','/cancel-revision/']:
            for extra in ({}, {'revision':stale}):
                response = self.client.post(url, dict(tier='Counter', qty=1, include='yes',
                                                      company='Tariro Studio', **extra), follow=True)
                self.assertContains(response, 'changed in another tab')
                self.assertEqual(self.client.session['revision'],current)
                self.assertEqual(self.client.session['basket']['pos']['qty'],4)
        self.assertNotIn('install', self.client.session)

    def test_empty_draft_does_not_reuse_initial_token(self):
        self.add()
        self.submit('/save/')
        self.client.post('/bundle/education/', {'revision':''})
        self.assertNotIn('basket', self.client.session)
