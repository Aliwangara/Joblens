"""
Django views for JobLens application.
"""
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .models import CV, Job, Company, MatchResult, Skill, UploadedCompanyFile
from .forms import CVUploadForm, CompanyLinksUploadForm, JobSearchForm
from .services.cv_parser import CVParser
from .services.job_scraper.indeed import IndeedScraper
from .services.job_scraper.linkedin import LinkedInScraper
from .services.job_scraper.glassdoor import GlassdoorScraper
from .services.job_scraper.monster import MonsterScraper
from .services.job_scraper.ziprecruiter import ZipRecruiterScraper
import time
from .services.company_link_scanner import CompanyLinkScanner
from .services.matcher import JobMatcher


def dashboard(request):
    """Main dashboard view showing CV summary and matched jobs."""
    # Get the latest CV
    latest_cv = CV.objects.filter(is_processed=True).first()
    
    # Get match results for the latest CV
    match_results = MatchResult.objects.none()
    if latest_cv:
        match_results = MatchResult.objects.filter(cv=latest_cv).select_related('job', 'job__company')
    
    # Get filter parameters
    min_score = request.GET.get('min_score', 0)
    tech_filter = request.GET.get('tech', '')
    company_filter = request.GET.get('company', '')
    source_filter = request.GET.get('source', '')
    
    try:
        min_score = float(min_score)
    except (ValueError, TypeError):
        min_score = 0
    
    # Apply filters
    if min_score > 0:
        match_results = match_results.filter(match_score__gte=min_score)
    
    if tech_filter:
        match_results = match_results.filter(matching_keywords__icontains=tech_filter)
    
    if company_filter:
        match_results = match_results.filter(job__company__name__icontains=company_filter)
    
    if source_filter:
        match_results = match_results.filter(job__source=source_filter)
    
    # Get distinct companies and technologies for filter dropdowns
    companies = Company.objects.all().order_by('name')
    all_techs = set()
    for result in MatchResult.objects.all():
        all_techs.update(result.matching_keywords or [])
    technologies = sorted(list(all_techs))
    
    # Order by match score descending
    match_results = match_results.order_by('-match_score')[:100]
    
    context = {
        'cv': latest_cv,
        'match_results': match_results,
        'companies': companies,
        'technologies': technologies,
        'min_score': min_score,
        'tech_filter': tech_filter,
        'company_filter': company_filter,
        'source_filter': source_filter,
    }
    
    return render(request, 'core/dashboard.html', context)


@require_http_methods(["GET", "POST"])
def upload_cv(request):
    """View for uploading and processing CV."""
    if request.method == 'POST':
        form = CVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            cv_instance = form.save(commit=False)
            cv_instance.original_filename = request.FILES['file'].name
            cv_instance.save()
            
            try:
                # Parse CV
                parser = CVParser(cv_instance.file)
                parsed_data = parser.parse()
                
                # Save parsed data
                cv_instance.parsed_text = parsed_data['text']
                cv_instance.detected_technologies = parsed_data['technologies']
                cv_instance.detected_job_titles = parsed_data['job_titles']
                cv_instance.is_processed = True
                cv_instance.save()
                
                # Save skills
                for skill_name in parsed_data['skills']:
                    skill, created = Skill.objects.get_or_create(name=skill_name)
                    cv_instance.skills.add(skill)
                
                messages.success(request, 'CV uploaded and processed successfully!')
                return redirect('dashboard')
                
            except Exception as e:
                cv_instance.delete()  # Delete if processing failed
                messages.error(request, f'Error processing CV: {str(e)}')
    else:
        form = CVUploadForm()
    
    return render(request, 'core/upload_cv.html', {'form': form})


@require_http_methods(["GET", "POST"])
def upload_company_links(request):
    """View for uploading company links file and processing."""
    if request.method == 'POST':
        form = CompanyLinksUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file_instance = form.save(commit=False)
            file_instance.original_filename = request.FILES['file'].name
            file_instance.save()
            
            try:
                # Save file to disk temporarily
                file_path = file_instance.file.path
                
                # Extract links from file
                scanner = CompanyLinkScanner(delay=4.0)  # Increased delay to avoid rate limiting
                links = scanner.extract_links_from_file(file_path)
                file_instance.total_links = len(links)
                file_instance.save()
                
                if not links:
                    messages.warning(request, 'No valid URLs found in the file.')
                    return redirect('upload_company_links')
                
                # Process each link (scrape jobs)
                jobs_found = 0
                for link in links:
                    try:
                        # Find careers page
                        careers_url = scanner.find_careers_page(link)
                        
                        # Get latest CV for matching BEFORE processing jobs
                        latest_cv = CV.objects.filter(is_processed=True).first()
                        
                        if not latest_cv:
                            messages.warning(request, 'Please upload a CV first. Company links will be processed but jobs won\'t be filtered.')
                        
                        matcher = JobMatcher() if latest_cv else None
                        MIN_MATCH_SCORE = 20.0  # Only save jobs with at least 20% match score
                        
                        # Scrape jobs
                        jobs = scanner.scrape_jobs_from_page(careers_url, max_jobs=20)
                        
                        for job_data in jobs:
                            # Skip if required fields are missing
                            if not job_data.get('title') or not job_data.get('company') or not job_data.get('url'):
                                continue
                            
                            # If CV exists, match BEFORE saving to filter
                            if latest_cv and matcher:
                                job_description = job_data.get('description', '') or job_data.get('title', '')
                                match_result = matcher.match(
                                    latest_cv.parsed_text,
                                    job_description
                                )
                                
                                # Only proceed if match score meets threshold
                                if match_result['match_score'] < MIN_MATCH_SCORE:
                                    continue
                            else:
                                # No CV, skip matching for now
                                match_result = None
                            
                            # Get or create company (ensure name is not empty)
                            company_name = job_data.get('company', 'Unknown Company') or 'Unknown Company'
                            company, _ = Company.objects.get_or_create(
                                name=company_name,
                                defaults={'website': link, 'careers_page_url': careers_url}
                            )
                            
                            # Ensure URL is valid
                            job_url = job_data.get('url', '')
                            if not job_url or not job_url.startswith('http'):
                                continue
                            
                            # Create or get job
                            job, created = Job.objects.get_or_create(
                                url=job_url,
                                defaults={
                                    'title': job_data.get('title', 'Untitled Job') or 'Untitled Job',
                                    'company': company,
                                    'location': job_data.get('location', ''),
                                    'description': job_data.get('description', ''),
                                    'source': 'uploaded_links',
                                }
                            )
                            
                            if created:
                                jobs_found += 1
                            
                            # Create match result if CV exists
                            if latest_cv and matcher and match_result:
                                try:
                                    MatchResult.objects.update_or_create(
                                        cv=latest_cv,
                                        job=job,
                                        defaults={
                                            'match_score': match_result['match_score'],
                                            'matching_keywords': match_result['matching_keywords']
                                        }
                                    )
                                except Exception as e:
                                    print(f"Error matching job {job.title}: {e}")
                        
                        file_instance.processed_links += 1
                        file_instance.save()
                        
                    except Exception as e:
                        print(f"Error processing link {link}: {e}")
                        # Still increment processed links count
                        file_instance.processed_links += 1
                        file_instance.save()
                        # Add extra delay after error to avoid rate limiting
                        time.sleep(5)
                        continue
                
                file_instance.jobs_found = jobs_found
                file_instance.is_processed = True
                file_instance.save()
                
                messages.success(
                    request,
                    f'Processed {file_instance.processed_links} links and found {jobs_found} jobs!'
                )
                return redirect('dashboard')
                
            except Exception as e:
                file_instance.delete()
                messages.error(request, f'Error processing file: {str(e)}')
    else:
        form = CompanyLinksUploadForm()
    
    return render(request, 'core/upload_links.html', {'form': form})


@require_http_methods(["GET", "POST"])
def scrape_jobs(request):
    """View for scraping jobs from job boards."""
    if request.method == 'POST':
        form = JobSearchForm(request.POST)
        if form.is_valid():
            keywords = form.cleaned_data['keywords']
            location = form.cleaned_data['location'] or ""
            source = form.cleaned_data['source']
            max_results = form.cleaned_data['max_results']
            
            try:
                # Initialize appropriate scraper
                if source == 'indeed':
                    scraper = IndeedScraper()
                elif source == 'linkedin':
                    scraper = LinkedInScraper()
                elif source == 'glassdoor':
                    scraper = GlassdoorScraper()
                elif source == 'monster':
                    scraper = MonsterScraper()
                elif source == 'ziprecruiter':
                    scraper = ZipRecruiterScraper()
                else:
                    messages.error(request, 'Invalid job source selected.')
                    return redirect('scrape_jobs')
                
                # Search for jobs
                jobs_data = scraper.search_jobs(keywords, location, max_results)
                
                if not jobs_data:
                    messages.warning(request, 'No jobs found. This might be due to anti-scraping measures.')
                    return redirect('scrape_jobs')
                
                # Get latest CV for matching
                latest_cv = CV.objects.filter(is_processed=True).first()
                
                if not latest_cv:
                    messages.warning(request, 'Please upload a CV first to match jobs. Scraping without CV will not filter results.')
                    return redirect('upload_cv')
                
                matcher = JobMatcher()
                MIN_MATCH_SCORE = 20.0  # Only save jobs with at least 20% match score
                
                jobs_created = 0
                jobs_matched = 0
                for job_data in jobs_data:
                    # Skip if required fields are missing
                    if not job_data.get('title') or not job_data.get('company') or not job_data.get('url'):
                        continue
                    
                    # Match BEFORE saving to filter out irrelevant jobs
                    job_description = job_data.get('description', '') or job_data.get('title', '')
                    match_result = matcher.match(
                        latest_cv.parsed_text,
                        job_description
                    )
                    
                    # Only proceed if match score meets threshold
                    if match_result['match_score'] < MIN_MATCH_SCORE:
                        continue
                    
                    # Get or create company
                    company, _ = Company.objects.get_or_create(name=job_data['company'])
                    
                    # Create or get job
                    job, created = Job.objects.get_or_create(
                        url=job_data['url'],
                        defaults={
                            'title': job_data['title'],
                            'company': company,
                            'location': job_data.get('location', ''),
                            'description': job_data.get('description', ''),
                            'source': source,
                        }
                    )
                    
                    if created:
                        jobs_created += 1
                    
                    # Always create match result (even for existing jobs)
                    MatchResult.objects.update_or_create(
                        cv=latest_cv,
                        job=job,
                        defaults={
                            'match_score': match_result['match_score'],
                            'matching_keywords': match_result['matching_keywords']
                        }
                    )
                    jobs_matched += 1
                
                messages.success(request, f'Found {jobs_matched} matching jobs from {source} (created {jobs_created} new, matched {jobs_matched} total)!')
                return redirect('dashboard')
                
            except Exception as e:
                messages.error(request, f'Error scraping jobs: {str(e)}')
    else:
        form = JobSearchForm()
    
    return render(request, 'core/scrape_jobs.html', {'form': form})

