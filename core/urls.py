"""
URL configuration for core app.
"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload-cv/', views.upload_cv, name='upload_cv'),
    path('upload-links/', views.upload_company_links, name='upload_company_links'),
    path('scrape-jobs/', views.scrape_jobs, name='scrape_jobs'),
]

