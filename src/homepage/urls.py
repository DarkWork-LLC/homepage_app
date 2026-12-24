"""URL routes for the homepage Django app."""
from django.urls import path

from . import views

app_name = 'homepage'

urlpatterns = [
    path('', views.home, name='home'),
    path('<slug:project>/', views.product, name='product'),
    path('<slug:project>/<slug:doc_type>/', views.document, name='document'),
]