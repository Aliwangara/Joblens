# JobLens - Job Aggregation & CV Matching System

A Django-based web application that scrapes jobs from multiple job boards, matches them against user-uploaded CVs, and processes company hiring links to find relevant opportunities.

## Features

- 📄 **CV Upload & Parsing**: Upload your CV (PDF, DOCX, TXT) and extract skills, technologies, and job titles
- 🔍 **Job Board Scraping**: Scrape jobs from Indeed, LinkedIn, and company career pages
- 📊 **Smart Matching**: AI-powered TF-IDF matching algorithm to score job relevance
- 🔗 **Company Link Processing**: Upload CSV/Excel/TXT files with company URLs and automatically scan their career pages
- 📈 **Dashboard**: Clean, minimal UI to view matched jobs with filtering capabilities

## Tech Stack

- **Backend**: Django 4.2+
- **Database**: SQLite (development)
- **Scraping**: Requests + BeautifulSoup4
- **NLP/Matching**: scikit-learn (TF-IDF)
- **File Processing**: Pandas, PyPDF2, pdfplumber, python-docx
- **UI**: Bootstrap 5

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Virtual environment (recommended)

## Installation & Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd JobLens
```

### 2. Create a Virtual Environment

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Note**: If you encounter issues with spaCy, you may need to download a language model:

```bash
python -m spacy download en_core_web_sm
```

However, this application uses scikit-learn for matching, so spaCy is optional.

### 4. Run Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create a Superuser (Optional, for Django Admin)

```bash
python manage.py createsuperuser
```

### 6. Create Media Directories

```bash
mkdir media
mkdir media\cvs
mkdir media\company_links
```

**On macOS/Linux:**
```bash
mkdir -p media/cvs media/company_links
```

### 7. Run the Development Server

```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## Usage

### 1. Upload Your CV

1. Navigate to the dashboard (`http://127.0.0.1:8000/`)
2. Click "Upload CV" or go to `/upload-cv/`
3. Upload your CV file (PDF, DOCX, or TXT)
4. The system will automatically:
   - Extract text from your CV
   - Identify skills and technologies
   - Parse job titles

### 2. Scrape Jobs from Job Boards

1. Go to "Scrape Jobs" or `/scrape-jobs/`
2. Enter keywords (e.g., "Python Developer")
3. Optionally enter a location
4. Select a job board (Indeed or LinkedIn)
5. Click "Search Jobs"
6. Jobs will be scraped and automatically matched against your CV

**Note**: Job board scraping may be limited due to anti-scraping measures. The scrapers are placeholder implementations that may require adjustments for production use.

### 3. Upload Company Links File

1. Go to "Upload Company Links" or `/upload-links/`
2. Upload a CSV, Excel, or TXT file containing company URLs
3. The system will:
   - Extract URLs from the file
   - Find each company's careers page
   - Scrape available job postings
   - Match jobs against your CV

**Example CSV format:**
```csv
https://company1.com
https://company2.com/careers
https://company3.com/jobs
```

### 4. View Matched Jobs

1. Go to the Dashboard (`/`)
2. View all matched jobs sorted by relevance score
3. Use filters to:
   - Filter by minimum match score
   - Filter by technology/keyword
   - Filter by company
   - Filter by job source

## Project Structure

```
JobLens/
├── core/                           # Main application
│   ├── models.py                   # Database models
│   ├── views.py                    # Django views
│   ├── forms.py                    # Form definitions
│   ├── urls.py                     # URL routing
│   ├── admin.py                    # Django admin configuration
│   ├── services/                   # Business logic services
│   │   ├── cv_parser.py           # CV parsing service
│   │   ├── matcher.py             # Job matching algorithm
│   │   ├── company_link_scanner.py # Company link processor
│   │   └── job_scraper/           # Job scraping modules
│   │       ├── base.py            # Base scraper class
│   │       ├── indeed.py          # Indeed scraper
│   │       └── linkedin.py        # LinkedIn scraper
│   ├── templates/                  # HTML templates
│   │   ├── dashboard.html
│   │   ├── upload_cv.html
│   │   ├── upload_links.html
│   │   └── scrape_jobs.html
│   └── static/                     # Static files (CSS, JS)
│       └── css/
├── jobmatcher/                     # Django project settings
│   ├── settings.py                 # Project settings
│   ├── urls.py                     # Root URL configuration
│   └── wsgi.py                     # WSGI configuration
├── media/                          # Uploaded files (created after first upload)
│   ├── cvs/
│   └── company_links/
├── manage.py                       # Django management script
└── requirements.txt                # Python dependencies
```

## Configuration

### Environment Variables

The application uses default settings for development. For production, you should:

1. Change `SECRET_KEY` in `jobmatcher/settings.py`
2. Set `DEBUG = False`
3. Configure proper database (PostgreSQL recommended)
4. Set up static file serving
5. Configure proper media file storage

### File Upload Limits

Default limits are set to 10MB. To change:
- Modify `FILE_UPLOAD_MAX_MEMORY_SIZE` in `settings.py`

## Extending Job Scrapers

To add new job board scrapers:

1. Create a new file in `core/services/job_scraper/` (e.g., `glassdoor.py`)
2. Inherit from `BaseJobScraper`:

```python
from .base import BaseJobScraper

class GlassdoorScraper(BaseJobScraper):
    def search_jobs(self, keywords: str, location: str = "", max_results: int = 20):
        # Implement scraping logic
        pass
```

3. Add the scraper to views.py and forms.py

## Troubleshooting

### Issue: "No module named 'spacy'"

**Solution**: spaCy is optional. The app primarily uses scikit-learn. You can remove spaCy from requirements.txt if not needed.

### Issue: PDF parsing not working

**Solution**: Ensure both PyPDF2 and pdfplumber are installed. The parser tries pdfplumber first, then falls back to PyPDF2.

### Issue: Job scraping returns empty results

**Solution**: Job boards have anti-scraping measures. The scrapers are placeholder implementations. For production:
- Consider using official APIs where available
- Implement browser automation (Selenium/Playwright)
- Add more sophisticated anti-detection measures

### Issue: Company link scanning not finding jobs

**Solution**: Company career pages have diverse structures. The scanner uses pattern matching but may not work for all sites. Consider:
- Manually verifying careers page URLs
- Adding site-specific scraping logic

## Development Notes

- The application is designed for local development
- SQLite is used for simplicity (not recommended for production)
- Scraping includes rate limiting to be respectful to target sites
- All file uploads are stored in the `media/` directory

## License

This project is provided as-is for educational and development purposes.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

