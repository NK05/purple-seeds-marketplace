import uuid
from django.db import models


class Request(models.Model):
    ref = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    revision = models.CharField(max_length=32, unique=True)
    snapshot = models.JSONField()
    created = models.DateTimeField(auto_now_add=True)
    company = models.CharField(max_length=80, default='Moyo Retail')
    events = models.JSONField(default=list)
    internal = models.JSONField(default=list)
    ticket = models.JSONField(default=dict)
    previous = models.CharField(max_length=20, blank=True)
    version = models.PositiveIntegerField(default=0)
    stage = models.PositiveSmallIntegerField(default=0)

    @property
    def number(self):
        return 'PS-' + self.ref.hex[:10].upper()

    @property
    def status(self):
        return STAGES[self.stage][0]

    @property
    def guidance(self):
        return STAGES[self.stage][1]

    @property
    def action(self):
        return STAGES[self.stage][2]


STAGES = [
    ('Received', 'Check the quantities and package choices with the supplier.', 'Start review'),
    ('In review', 'Confirm the first month’s costs and agree a start date.', 'Approve quote'),
    ('Onboarding', 'Choose a project contact and agree who needs access.', 'Begin setup'),
    ('Implementation', 'Test the configuration with your team before handover.', 'Complete handover'),
    ('Support', 'Handover complete. Quote your reference when asking for help.', ''),
    ('Support requested', 'The supplier can see your support request.', 'Resolve ticket'),
    ('Changes requested', 'Update the estimate and submit a new version.', ''),
    ('Declined', 'Review the supplier feedback below.', ''),
    ('Superseded', 'A revised quotation has been submitted.', ''),
]
