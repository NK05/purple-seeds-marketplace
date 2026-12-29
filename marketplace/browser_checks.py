"""Run explicitly with python manage.py test marketplace.browser_checks."""
import os
from pathlib import Path
import secrets
import subprocess
from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from .models import Request
from .services.packages import BUNDLES, build
from .views import estimate
from types import SimpleNamespace


class BrowserTest(StaticLiveServerTestCase):
    host = '127.0.0.1'

    def test_customer_and_supplier(self):
        password = secrets.token_urlsafe()
        User.objects.create_user('operator', password=password, is_staff=True)
        for key, company, stage in [('education','Chiedza Academy',2),('services','Mavambo Advisory',3),
                                   ('small','Tariro Studio',1),('retail','Moyo Retail',4)]:
            snapshot = estimate(SimpleNamespace(session={}), build(key))
            Request.objects.create(revision=key, company=company, stage=stage, snapshot=snapshot)
        script = Path(__file__).resolve().parents[1] / 'tests' / 'browser.cjs'
        subprocess.run(['node', str(script)], check=True,
                       env=dict(os.environ, TEST_PASS=password, TEST_URL=self.live_server_url))
