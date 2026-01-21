"""
ZipRecruiter job scraper.
Note: ZipRecruiter has anti-scraping measures. This is a placeholder implementation.
"""
import re
from typing import List, Dict
from .base import BaseJobScraper


class ZipRecruiterScraper(BaseJobScraper):
    """Scraper for ZipRecruiter job board."""

    BASE_URL = "https://www.ziprecruiter.com/jobs-search"

    def search_jobs(self, keywords: str, location: str = "", max_results: int = 20) -> List[Dict]:
        """
        Search for jobs on ZipRecruiter.
        
        WARNING: This is a placeholder implementation. ZipRecruiter actively blocks scrapers.
        For production use, consider:
        - Using ZipRecruiter's official API
        - Implementing browser automation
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
                'search': keywords,
                'location': location if location else '',
            }
            
            response = self._make_request(self.BASE_URL, params=params)
            soup = self._parse_html(response.text)
            
            # ZipRecruiter's HTML structure (this may change frequently)
            job_listings = soup.find_all('div', class_=re.compile(r'job_result|job-content', re.I))[:max_results]
            
            # Fallback patterns
            if not job_listings:
                job_listings = soup.find_all('article', class_=re.compile(r'job', re.I))[:max_results]
            
            for listing in job_listings:
                try:
                    title_elem = listing.find(['h2', 'h3', 'a'], class_=re.compile(r'title|job-title', re.I))
                    company_elem = listing.find(['span', 'div', 'a'], class_=re.compile(r'company|employer', re.I))
                    location_elem = listing.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    
                    if not title_elem or not company_elem:
                        continue
                    
                    title = self._clean_text(title_elem.get_text())
                    company = self._clean_text(company_elem.get_text())
                    location_text = self._clean_text(location_elem.get_text()) if location_elem else ""
                    
                    # Get job URL
                    url = ""
                    if title_elem.name == 'a' and title_elem.get('href'):
                        url = title_elem['href']
                    elif listing.find('a', class_=re.compile(r'job-link|title', re.I), href=True):
                        link = listing.find('a', class_=re.compile(r'job-link|title', re.I), href=True)
                        url = link['href']
                    
                    if url and url.startswith('/'):
                        url = f"https://www.ziprecruiter.com{url}"
                    
                    if not url:
                        continue
                    
                    # Try to get description/snippet
                    desc_elem = listing.find(['div', 'p'], class_=re.compile(r'description|snippet|summary', re.I))
                    description = self._clean_text(desc_elem.get_text()) if desc_elem else ""
                    
                    jobs.append({
                        'title': title,
                        'company': company,
                        'location': location_text,
                        'url': url,
                        'description': description[:200]
                    })
                except Exception as e:
                    print(f"Error parsing ZipRecruiter job listing: {e}")
                    continue
                    
        except Exception as e:
            print(f"ZipRecruiter scraping error: {e}")
            
        return jobs

