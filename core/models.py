"""
Database models for JobLens application.
"""
from django.db import models
from django.core.validators import FileExtensionValidator
import os


class Skill(models.Model):
    """Stores skills extracted from CVs."""
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class CV(models.Model):
    """Stores uploaded CV files and parsed data."""
    file = models.FileField(
        upload_to='cvs/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'docx', 'txt'])]
    )
    original_filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    parsed_text = models.TextField(blank=True)
    skills = models.ManyToManyField(Skill, blank=True)
    detected_technologies = models.JSONField(default=list, blank=True)
    detected_job_titles = models.JSONField(default=list, blank=True)
    is_processed = models.BooleanField(default=False)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"CV: {self.original_filename}"

    def get_file_extension(self):
        """Returns the file extension."""
        return os.path.splitext(self.original_filename)[1].lower()


class Company(models.Model):
    """Stores company information."""
    name = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    careers_page_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Companies'

    def __str__(self):
        return self.name


class Job(models.Model):
    """Stores job postings scraped from various sources."""
    SOURCE_CHOICES = [
        ('indeed', 'Indeed'),
        ('linkedin', 'LinkedIn'),
        ('glassdoor', 'Glassdoor'),
        ('monster', 'Monster'),
        ('ziprecruiter', 'ZipRecruiter'),
        ('company_page', 'Company Career Page'),
        ('uploaded_links', 'Uploaded Company Links'),
    ]

    title = models.CharField(max_length=300)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='jobs')
    location = models.CharField(max_length=200, blank=True)
    url = models.URLField(unique=True)
    description = models.TextField(blank=True)
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES)
    scraped_at = models.DateTimeField(auto_now_add=True)
    keywords = models.JSONField(default=list, blank=True)  # Keywords extracted from job description

    class Meta:
        ordering = ['-scraped_at']
        indexes = [
            models.Index(fields=['source', '-scraped_at']),
        ]

    def __str__(self):
        return f"{self.title} at {self.company.name}"


class MatchResult(models.Model):
    """Stores CV-to-Job matching results with scores."""
    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name='matches')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='matches')
    match_score = models.FloatField(default=0.0)  # 0-100
    matching_keywords = models.JSONField(default=list, blank=True)  # Keywords that matched
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-match_score', '-created_at']
        unique_together = ['cv', 'job']
        indexes = [
            models.Index(fields=['cv', '-match_score']),
        ]

    def __str__(self):
        return f"Match: {self.cv.original_filename} -> {self.job.title} ({self.match_score:.1f}%)"


class UploadedCompanyFile(models.Model):
    """Stores uploaded files containing company hiring links."""
    file = models.FileField(
        upload_to='company_links/',
        validators=[FileExtensionValidator(allowed_extensions=['csv', 'xlsx', 'xls', 'txt'])]
    )
    original_filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)
    total_links = models.IntegerField(default=0)
    processed_links = models.IntegerField(default=0)
    jobs_found = models.IntegerField(default=0)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Company Links: {self.original_filename}"

