"""
Company Link Scanner Service
Processes uploaded files containing company URLs and scrapes their career pages.
"""
import re
import csv
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import pandas as pd
import time


class CompanyLinkScanner:
    """Service for scanning company career pages from uploaded link files."""

    def __init__(self, delay: float = 3.0):
        """
        Initialize scanner with delay between requests.
        
        Args:
            delay: Delay in seconds between requests (default: 3.0)
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })

    def extract_links_from_file(self, file_path: str) -> List[str]:
        """
        Extract URLs from uploaded file (CSV, Excel, or TXT).
        
        Args:
            file_path: Path to uploaded file
            
        Returns:
            List of URLs
        """
        links = []
        file_extension = file_path.lower().split('.')[-1]
        
        try:
            if file_extension == 'csv':
                links = self._extract_from_csv(file_path)
            elif file_extension in ['xlsx', 'xls']:
                links = self._extract_from_excel(file_path)
            elif file_extension == 'txt':
                links = self._extract_from_txt(file_path)
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
        except Exception as e:
            print(f"Error extracting links from file: {e}")
            raise
        
        # Validate and clean URLs
        valid_links = []
        for link in links:
            cleaned = self._clean_url(link)
            if cleaned and self._is_valid_url(cleaned):
                valid_links.append(cleaned)
        
        return valid_links

    def _extract_from_csv(self, file_path: str) -> List[str]:
        """Extract URLs from CSV file."""
        links = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                for cell in row:
                    if cell:
                        # Try to find URLs in the cell
                        urls = re.findall(r'https?://[^\s,]+', cell)
                        links.extend(urls)
                        # Also check if entire cell is a URL
                        if self._is_valid_url(cell.strip()):
                            links.append(cell.strip())
        return links

    def _extract_from_excel(self, file_path: str) -> List[str]:
        """Extract URLs from Excel file."""
        links = []
        try:
            df = pd.read_excel(file_path)
            for column in df.columns:
                for value in df[column]:
                    if pd.notna(value):
                        value_str = str(value)
                        # Try to find URLs in the cell
                        urls = re.findall(r'https?://[^\s,]+', value_str)
                        links.extend(urls)
                        # Also check if entire cell is a URL
                        if self._is_valid_url(value_str.strip()):
                            links.append(value_str.strip())
        except Exception as e:
            raise ValueError(f"Error reading Excel file: {e}")
        
        return links

    def _extract_from_txt(self, file_path: str) -> List[str]:
        """Extract URLs from TXT file."""
        links = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                # Find URLs in line
                urls = re.findall(r'https?://[^\s]+', line)
                links.extend(urls)
                # Also check if entire line is a URL
                if self._is_valid_url(line):
                    links.append(line)
        return links

    def _clean_url(self, url: str) -> str:
        """Clean and normalize URL."""
        url = url.strip()
        # Remove trailing punctuation that might have been included
        url = re.sub(r'[.,;:!?]+$', '', url)
        return url

    def _is_valid_url(self, url: str) -> bool:
        """Check if string is a valid URL."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False

    def find_careers_page(self, company_url: str) -> str:
        """
        Try to find company careers page.
        Common patterns: /careers, /jobs, /join-us, /hiring, etc.
        
        Args:
            company_url: Base company website URL
            
        Returns:
            Careers page URL if found, otherwise original URL
        """
        if not self._is_valid_url(company_url):
            return company_url
        
        # Common careers page paths
        careers_paths = [
            '/careers', '/jobs', '/join-us', '/hiring', '/careers/jobs',
            '/open-positions', '/opportunities', '/work-with-us'
        ]
        
        # First, try to access the base URL
        try:
            response = self.session.get(company_url, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                
                # Look for links containing careers/jobs keywords
                for link in soup.find_all('a', href=True):
                    href = link.get('href', '').lower()
                    text = link.get_text().lower()
                    
                    if any(keyword in href or keyword in text for keyword in ['career', 'job', 'hiring', 'join']):
                        full_url = urljoin(company_url, link['href'])
                        return full_url
        except Exception as e:
            print(f"Error finding careers page for {company_url}: {e}")
        
        # Try common paths
        for path in careers_paths:
            try:
                test_url = urljoin(company_url.rstrip('/'), path)
                response = self.session.get(test_url, timeout=5, allow_redirects=True)
                if response.status_code == 200:
                    return test_url
            except:
                continue
        
        return company_url

    def scrape_jobs_from_page(self, url: str, max_jobs: int = 50) -> List[Dict]:
        """
        Scrape job listings from a company careers page.
        This is a best-effort approach as different companies have different page structures.
        
        Args:
            url: Careers page URL
            max_jobs: Maximum number of jobs to scrape
            
        Returns:
            List of job dictionaries with keys: title, company, location, url, description
        """
        jobs = []
        
        try:
            time.sleep(self.delay)  # Rate limiting
            response = self.session.get(url, timeout=15, allow_redirects=True)
            
            # Handle rate limiting and forbidden errors
            if response.status_code == 429:
                print(f"Rate limited for {url}, waiting longer...")
                time.sleep(10)  # Wait longer if rate limited
                return []  # Return empty to avoid further rate limiting
            
            if response.status_code == 403:
                print(f"Access forbidden for {url} - likely anti-scraping protection")
                return []
            
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Extract company name from URL or page title
            company_name = self._extract_company_name(url, soup)
            
            # Try multiple common job listing patterns
            job_elements = []
            
            # Pattern 1: Common job listing classes
            patterns = [
                ('div', {'class': re.compile(r'job|position|opening|listing', re.I)}),
                ('article', {'class': re.compile(r'job|position', re.I)}),
                ('li', {'class': re.compile(r'job|position', re.I)}),
                ('a', {'href': re.compile(r'/job|/position|/career', re.I)}),
            ]
            
            for tag, attrs in patterns:
                elements = soup.find_all(tag, attrs)
                job_elements.extend(elements[:max_jobs])
            
            # If no specific patterns found, look for links containing job-related keywords
            if not job_elements:
                all_links = soup.find_all('a', href=True)
                for link in all_links:
                    href = link.get('href', '').lower()
                    text = link.get_text().lower()
                    if any(keyword in href or keyword in text for keyword in ['job', 'position', 'opening', 'career']):
                        if len(text.strip()) > 5 and len(text.strip()) < 100:  # Reasonable job title length
                            job_elements.append(link)
            
            # Extract job information
            for element in job_elements[:max_jobs]:
                try:
                    job_data = self._extract_job_from_element(element, company_name, url)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    print(f"Error extracting job from element: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error scraping jobs from {url}: {e}")
        
        return jobs

    def _extract_company_name(self, url: str, soup: BeautifulSoup) -> str:
        """Extract company name from URL or page title."""
        # Try to get from page title
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text()
            # Remove common suffixes
            title = re.sub(r'\s*-\s*(Careers|Jobs|Hiring).*$', '', title, flags=re.I)
            if title.strip():
                return title.strip()
        
        # Extract from URL domain
        parsed = urlparse(url)
        domain = parsed.netloc.replace('www.', '')
        return domain.split('.')[0].title()

    def _extract_job_from_element(self, element, company_name: str, base_url: str) -> Dict:
        """Extract job information from HTML element."""
        # Try to get job title
        title = None
        title_elem = element.find(['h1', 'h2', 'h3', 'h4', 'span', 'a'], class_=re.compile(r'title|job', re.I))
        if title_elem:
            title = title_elem.get_text().strip()
        elif element.name == 'a':
            title = element.get_text().strip()
        else:
            title = element.get_text().strip().split('\n')[0].strip()
        
        if not title or len(title) < 3:
            return None
        
        # Get job URL
        url = None
        if element.name == 'a':
            href = element.get('href')
            if href:
                url = urljoin(base_url, href)
        else:
            link = element.find('a', href=True)
            if link:
                url = urljoin(base_url, link['href'])
        
        if not url:
            url = base_url  # Fallback to careers page
        
        # Try to get location
        location = ""
        location_elem = element.find(['span', 'div'], class_=re.compile(r'location|city', re.I))
        if location_elem:
            location = location_elem.get_text().strip()
        
        # Try to get description
        description = ""
        desc_elem = element.find(['p', 'div'], class_=re.compile(r'description|summary', re.I))
        if desc_elem:
            description = desc_elem.get_text().strip()[:200]
        
        return {
            'title': title[:200],  # Limit title length
            'company': company_name,
            'location': location[:100],
            'url': url,
            'description': description
        }

