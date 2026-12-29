from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from marketplace import views as v

urlpatterns = [
    path('company/', v.select_company),
    path('cancel-revision/', v.cancel_revision),
    path('supplier/demo/', v.demo),
    path('supplier/detail/<uuid:ref>/', v.detail, name='detail'),
    path('requests/<uuid:ref>/revise/', v.revise),
    path('', v.shop, name='shop'),
    path('bundle/<slug:key>/', v.bundle),
    path('configure/<slug:slug>/', v.configure, name='configure'),
    path('estimate/', v.review, name='review'),
    path('remove/<slug:slug>/', v.remove),
    path('install/', v.install),
    path('save/', v.save),
    path('requests/', v.history, name='history'),
    path('requests/<uuid:ref>/pdf/', v.pdf),
    path('requests/<uuid:ref>/support/', v.support),
    path('supplier/', v.supplier, name='supplier'),
    path('supplier/<uuid:ref>/', v.advance),
    path('login/', LoginView.as_view(template_name='login.html')),
    path('logout/', LogoutView.as_view(next_page='/')),
]
