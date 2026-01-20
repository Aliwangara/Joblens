"""
Django admin configuration for core models.
"""
from django.contrib import admin
from .models import CV, Skill, Job, Company, MatchResult, UploadedCompanyFile


@admin.register(CV)
class CVAdmin(admin.ModelAdmin):
    list_display = ['original_filename', 'uploaded_at', 'is_processed']
    list_filter = ['is_processed', 'uploaded_at']
    filter_horizontal = ['skills']


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'website', 'created_at']
    search_fields = ['name', 'website']


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'location', 'source', 'scraped_at']
    list_filter = ['source', 'scraped_at']
    search_fields = ['title', 'company__name', 'description']


@admin.register(MatchResult)
class MatchResultAdmin(admin.ModelAdmin):
    list_display = ['cv', 'job', 'match_score', 'created_at']
    list_filter = ['created_at', 'match_score']
    search_fields = ['cv__original_filename', 'job__title']


@admin.register(UploadedCompanyFile)
class UploadedCompanyFileAdmin(admin.ModelAdmin):
    list_display = ['original_filename', 'uploaded_at', 'is_processed', 'total_links', 'jobs_found']
    list_filter = ['is_processed', 'uploaded_at']

