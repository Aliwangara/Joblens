"""
Glassdoor job scraper.
Note: Glassdoor has anti-scraping measures. This is a placeholder implementation.
"""
import re
from typing import List, Dict
from .base import BaseJobScraper


class GlassdoorScraper(BaseJobScraper):
    """Scraper for Glassdoor job board."""

    BASE_URL = "https://www.glassdoor.com/Job/jobs.htm"

    def search_jobs(self, keywords: str, location: str = "", max_results: int = 20) -> List[Dict]:
        """
        Search for jobs on Glassdoor.
        
        WARNING: This is a placeholder implementation. Glassdoor actively blocks scrapers.
        For production use, consider:
        - Using Glassdoor's official API
        - Implementing browser automation (Selenium/Playwright)
        - Using proxy services
        
        Args:
            keywords: Search keywords
            location: Location filter
            max_results: Maximum number of results
            
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        try:
            params = {
                'sc.keyword': keywords,
                'locT': 'C',
                'locId': location if location else '',
            }
            
            response = self._make_request(self.BASE_URL, params=params)
            soup = self._parse_html(response.text)
            
            # Glassdoor's HTML structure (this may change frequently)
            job_listings = soup.find_all('li', class_='react-job-listing')[:max_results]
            
            for listing in job_listings:
                try:
                    # Try to find job title
                    title_elem = listing.find(['a', 'h2'], class_=re.compile(r'jobTitle|job-link', re.I))
                    if not title_elem:
                        title_elem = listing.find('a', {'data-test': 'job-link'})
                    
                    # Try to find company
                    company_elem = listing.find(['span', 'div'], class_=re.compile(r'company', re.I))
                    if not company_elem:
                        company_elem = listing.find('a', {'data-test': 'company-link'})
                    
                    # Try to find location
                    location_elem = listing.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    if not location_elem:
                        location_elem = listing.find('span', {'data-test': 'job-location'})
                    
                    if not title_elem or not company_elem:
                        continue
                    
                    title = self._clean_text(title_elem.get_text())
                    company = self._clean_text(company_elem.get_text())
                    location_text = self._clean_text(location_elem.get_text()) if location_elem else ""
                    
                    # Get job URL
                    url = ""
                    if title_elem.name == 'a' and title_elem.get('href'):
                        url_path = title_elem['href']
                        if url_path.startswith('/'):
                            url = f"https://www.glassdoor.com{url_path}"
                        else:
                            url = url_path
                    elif listing.find('a', href=True):
                        link = listing.find('a', href=True)
                        url = link['href']
                        if url.startswith('/'):
                            url = f"https://www.glassdoor.com{url}"
                    
                    if not url:
                        continue
                    
                    # Try to get snippet
                    snippet_elem = listing.find(['div', 'span'], class_=re.compile(r'jobDescription|snippet', re.I))
                    description = self._clean_text(snippet_elem.get_text()) if snippet_elem else ""
                    
                    jobs.append({
                        'title': title,
                        'company': company,
                        'location': location_text,
                        'url': url,
                        'description': description[:200]
                    })
                except Exception as e:
                    print(f"Error parsing Glassdoor job listing: {e}")
                    continue
                    
        except Exception as e:
            print(f"Glassdoor scraping error: {e}")
            
        return jobs

