from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from .models import Request
from .services.packages import BUNDLES, build, period, INSTALL
from .services.document import document
from uuid import uuid4
from django import forms
from django.http import Http404
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .services.catalog import CATALOG, get_solution_by_slug, list_suites
from .services.pricing import compute_quote


def product(slug):
    item = get_solution_by_slug(slug)
    if not item:
        raise Http404
    return item


class Package(forms.Form):
    tier = forms.ChoiceField()
    addons = forms.MultipleChoiceField(required=False)
    qty = forms.IntegerField(min_value=1, max_value=99, initial=1)

    def __init__(self, item, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field, key in [('tier', 'tiers'), ('addons', 'addons')]:
            self.fields[field].choices = [(v['name'], v['name']) for v in item[key]]


def estimate(request, basket=None):
    lines = []
    if basket is None:
        basket = request.session.get('basket', {})
    for slug, data in basket.items():
        item = product(slug)
        price = compute_quote(item, data['tier'], data['addons'], data['qty'])
        tier = next(t for t in item['tiers'] if t['name'] == data['tier'])
        lines.append(dict(data, unit=tier['unit'], period=period(item, data['tier']), title=item['title'], slug=slug, **price))
    once = sum(line['once'] for line in lines)
    monthly = sum(line['monthly'] for line in lines)
    install = INSTALL if lines and request.session.get('install') else 0
    return dict(lines=lines, once=once, monthly=monthly, install=install,
                fee=INSTALL, total=once + monthly + install)


def shop(request):
    suite = request.GET.get('suite', '')
    q = request.GET.get('q', '').strip()[:80]
    items = [p for p in CATALOG if (not suite or p['suite'] == suite)
             and q.casefold() in ' '.join([p['title'], p['subcategory'], p['short_description'],
                                           *p['features'], *p['best_for'], p['aliases'], *[x['name'] for x in p['tiers']+p['addons']]]).casefold()]
    bundles = {}
    for key, definition in BUNDLES.items():
        total = sum(compute_quote(product(slug), **{'tier_name': v['tier'], 'addon_names': v['addons'], 'qty': v['qty']})['total']
                    for slug, v in build(key).items())
        bundles[key] = (*definition, total)
    return render(request, 'shop.html', dict(bundles=bundles, items=items, suites=list_suites(), suite=suite, q=q))


from functools import wraps


def current_draft(view):
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if request.method == 'POST' and request.POST.get('revision') != request.session.get('revision', ''):
            messages.error(request, 'Your estimate changed in another tab. Review the latest choices before trying again.')
            return redirect('review')
        return view(request, *args, **kwargs)
    return guarded


@require_POST
@current_draft
def select_company(request):
    name = request.POST.get('company')
    if name not in COMPANIES or request.session.get('prior') or not request.session.get('basket'):
        return HttpResponse('Choose a valid business for this draft.', status=400)
    request.session.update(dict(company=name, revision=uuid4().hex))
    return redirect('review')


@current_draft
def configure(request, slug):
    item = product(slug)
    basket = request.session.get('basket', {})
    current = basket.get(slug, {'tier': item['tiers'][0]['name'], 'addons': [], 'qty': 1})
    form = Package(item, request.POST if request.method == 'POST' else None, initial=current)
    if request.method == 'POST' and form.is_valid():
        basket[slug] = form.cleaned_data
        request.session['basket'] = basket
        request.session['revision'] = uuid4().hex
        return redirect('review')
    return render(request, 'configure.html', dict(item=item, form=form, editing=slug in basket))


@require_POST
@current_draft
def remove(request, slug):
    basket = request.session.get('basket', {})
    basket.pop(slug, None)
    if not basket:
        request.session.pop('install', None)

    request.session['basket'] = basket
    request.session['revision'] = uuid4().hex
    return redirect('review')


def review(request):
    data = estimate(request)
    return render(request, 'review.html', dict(data, quote=data, companies=COMPANIES))


@require_POST
@current_draft
def bundle(request, key):
    if key not in BUNDLES:
        raise Http404
    current = request.session.get('basket', {})
    recommended = build(key)
    overlap = [slug for slug in recommended if slug in current and current[slug] != recommended[slug]]
    choice = request.POST.get('choice')
    if overlap and choice not in ('keep', 'apply'):
        choices = []
        for value, heading, label, basket in [
            ('keep', 'Current selections', 'Keep my choices', recommended | current),
            ('apply', 'Recommended setup', 'Use bundle settings', current | recommended),
        ]:
            quote = estimate(request, basket)
            choices.append(dict(key=value, heading=heading, label=label, total=quote['total'],
                                lines=[line for line in quote['lines'] if line['slug'] in overlap]))
        return render(request, 'conflict.html', dict(choices=choices, title=BUNDLES[key][0]))
    request.session['basket'] = current | recommended if choice == 'apply' else recommended | current
    request.session['revision'] = uuid4().hex
    return redirect('review')


@require_POST
@current_draft
def cancel_revision(request):
    if request.session.get('prior') and request.POST.get('revision') == request.session.get('revision'):
        for field in ('basket', 'revision', 'install', 'prior', 'company'):
            request.session.pop(field, None)
        request.session['revision'] = uuid4().hex
    return redirect('history')


@require_POST
@current_draft
def install(request):
    if request.session.get('basket'):
        request.session['install'] = request.POST.get('include') == 'yes'
        request.session['revision'] = uuid4().hex
    return redirect('review')


def mine(request):
    return Request.objects.filter(pk__in=request.session.get('records', [])).order_by('-created')


def history(request):
    return render(request, 'history.html', {'records': mine(request)})


def pdf(request, ref):
    records = Request.objects if request.user.is_staff else mine(request)
    record = get_object_or_404(records, pk=ref)
    response = HttpResponse(document(record), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{record.number}.pdf"'
    response['Cache-Control'] = 'private, no-store'
    return response


from django.db import transaction
from django.utils.timezone import now
from django.contrib import messages
from .models import STAGES

COMPANIES = ['Moyo Retail', 'Chiedza Academy', 'Mavambo Advisory', 'Tariro Studio']


def event(label, detail=''):
    return dict(label=label, detail=detail, date=now().strftime('%d %b %Y %H:%M UTC'))


def change(record, stage, label, detail='', **fields):
    return Request.objects.filter(pk=record.pk, version=record.version).update(
        stage=stage, version=record.version + 1, events=[*record.events, event(label, detail)], **fields)


@require_POST
@transaction.atomic
@current_draft
def save(request):
    session = request.session
    if not session.get('basket') or request.POST.get('revision') != session.get('revision'):
        return redirect('review')
    company = request.POST.get('company', session.get('company', COMPANIES[0]))
    if company not in COMPANIES:
        return HttpResponse('Choose a demo organisation', status=400)
    prior = session.get('prior')
    old = get_object_or_404(mine(request), pk=prior, stage=6) if prior else None
    record, created = Request.objects.get_or_create(
        revision=session['revision'], defaults=dict(snapshot=estimate(request),
        company=old.company if old else company, previous=old.number if old else '',
        events=[event('Submitted')]))
    if old and created and not change(old, 8, 'Superseded', record.number):
        transaction.set_rollback(True)
        return redirect('history')
    session['records'] = [str(record.pk), *session.get('records', [])][:10]
    for field in ('basket', 'revision', 'install', 'prior', 'company'):
        session.pop(field, None)
    session['revision'] = uuid4().hex
    return redirect('history')


@require_POST
@current_draft
def revise(request, ref):
    record = get_object_or_404(mine(request), pk=ref, stage=6)
    if request.session.get('basket') or request.session.get('prior'):
        messages.error(request, 'Finish the current estimate or cancel its revision first.')
        return redirect('history')
    request.session.update(dict(prior=str(ref), company=record.company, revision=uuid4().hex,
        install=bool(record.snapshot['install']),
        basket={line['slug']: {key: line[key] for key in ('tier','qty','addons')}
                for line in record.snapshot['lines']}))
    return redirect('review')


@require_POST
def support(request, ref):
    record = mine(request).filter(pk=ref, stage=4).first()
    issue = request.POST.get('issue', '').strip()
    priority = request.POST.get('priority')
    if record and 1 <= len(issue) <= 300 and priority in ('Normal', 'Urgent') and request.POST.get('version') == str(record.version):
        change(record, 5, priority + ' support', issue, ticket=dict(issue=issue, priority=priority, owner='Unassigned'))
    else:
        messages.error(request, 'Check the request status, priority and issue description.')
    return redirect('history')


@staff_member_required(login_url='/login/')
def supplier(request):
    from django.core.paginator import Paginator
    from django.db.models import Count, Q, CharField
    from django.db.models.functions import Cast, Replace
    from django.db.models import Value

    records = Request.objects.order_by('-created')
    totals = dict(records.values_list('stage').annotate(Count('pk')))
    counts = [dict(id=str(i), name=s[0], count=totals.get(i, 0)) for i, s in enumerate(STAGES)]
    status = request.GET.get('status', '')
    query = request.GET.get('q', '').strip()[:80]
    if status in [c['id'] for c in counts]:
        records = records.filter(stage=int(status))
    if query:
        ref = query.upper().removeprefix('PS-')
        records = records.alias(code=Replace(Cast('ref', CharField()), Value('-'), Value('')))
        records = records.filter(Q(company__icontains=query) | Q(code__istartswith=ref))
    page = Paginator(records.defer('internal', 'events', 'ticket'), 8).get_page(request.GET.get('page'))
    return render(request, 'queue.html', dict(page=page, counts=counts,
                  pending=counts[0]['count']+counts[1]['count'], status=status, q=query))


@staff_member_required(login_url='/login/')
def detail(request, ref):
    return render(request, 'history.html', dict(records=[get_object_or_404(Request, pk=ref)], desk=True))


def demo(request):
    # No staff session, database records or privileged operations in the tour.
    steps = [
        ('Review', 'Check the opening costs', 'Moyo Retail needs two tills, two hardware kits and one clinic visit. The owner wants to see what gift cards add to the bill.'),
        ('Revision', 'Compare the revised estimate', 'The owner removes Gift Cards. Two tills at $15 less each save $30 a month. The original estimate remains available.'),
        ('Handover', 'Test both tills', 'The supplier approves the revision, agrees a setup date and tests a sale and refund on each till before handover.'),
        ('Support', 'Resolve the scanner issue', 'The second till stops recognising the scanner. A technician claims the urgent ticket, reconnects the scanner and records a successful test sale.'),
    ]
    step = request.GET.get('step', '1')
    index = int(step) if step in ('1','2','3','4') else 1
    basket = build('retail')
    if index > 1:
        basket['pos']['addons'] = []
    quote = estimate(request, basket)
    quote.update(install=INSTALL, total=quote['once'] + quote['monthly'] + INSTALL)
    return render(request, 'tour.html', dict(steps=steps, step=index, current=steps[index-1], quote=quote))


@staff_member_required(login_url='/login/')
@require_POST
def advance(request, ref):
    r = get_object_or_404(Request, pk=ref)
    post = request.POST
    action = post.get('action','advance')
    note = post.get('note','').strip()[:300]
    if post.get('version') != str(r.version) or post.get('stage') != str(r.stage):
        messages.error(request, 'Record changed. Review the latest status.')
    elif action == 'note' and note:
        Request.objects.filter(pk=ref, version=r.version).update(
            internal=[*r.internal, event(request.user.get_username(), note)], version=r.version+1)
    elif r.stage == 1 and action in ('revise','reject') and note:
        stage = 6 if action == 'revise' else 7
        change(r, stage, STAGES[stage][0], note)
    elif action == 'advance' and r.stage in (0,1,2,3):
        change(r, r.stage+1, r.action, note)
    elif action == 'assign' and r.stage == 5:
        change(r, 5, 'Assigned to support team', ticket=dict(r.ticket, owner=request.user.get_username()))
    elif action == 'advance' and r.stage == 5 and note and r.ticket.get('owner') == request.user.get_username():
        change(r, 4, 'Resolved', note, ticket=dict(r.ticket, resolution=note))
    else:
        messages.error(request,'Provide a reason or claim the ticket before resolving it.')
    return redirect('detail', ref=ref)