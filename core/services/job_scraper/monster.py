"""
Monster job scraper.
Note: Monster has anti-scraping measures. This is a placeholder implementation.
"""
import re
from typing import List, Dict
from .base import BaseJobScraper


class MonsterScraper(BaseJobScraper):
    """Scraper for Monster job board."""

    BASE_URL = "https://www.monster.com/jobs/search"

    def search_jobs(self, keywords: str, location: str = "", max_results: int = 20) -> List[Dict]:
        """
        Search for jobs on Monster.
        
        WARNING: This is a placeholder implementation. Monster actively blocks scrapers.
        For production use, consider:
        - Using Monster's official API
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
                'q': keywords,
                'where': location if location else '',
            }
            
            response = self._make_request(self.BASE_URL, params=params)
            soup = self._parse_html(response.text)
            
            # Monster's HTML structure (this may change frequently)
            job_cards = soup.find_all('section', {'data-testid': 'job-card'})[:max_results]
            
            # Fallback to common patterns if data-testid not found
            if not job_cards:
                job_cards = soup.find_all('div', class_=re.compile(r'job-card|job-listing', re.I))[:max_results]
            
            for card in job_cards:
                try:
                    title_elem = card.find(['h2', 'h3', 'a'], class_=re.compile(r'title|job-title', re.I))
                    company_elem = card.find(['span', 'div'], class_=re.compile(r'company', re.I))
                    location_elem = card.find(['span', 'div'], class_=re.compile(r'location', re.I))
                    
                    if not title_elem or not company_elem:
                        continue
                    
                    title = self._clean_text(title_elem.get_text())
                    company = self._clean_text(company_elem.get_text())
                    location_text = self._clean_text(location_elem.get_text()) if location_elem else ""
                    
                    # Get job URL
                    url = ""
                    if title_elem.name == 'a' and title_elem.get('href'):
                        url = title_elem['href']
                    elif card.find('a', href=True):
                        link = card.find('a', href=True)
                        url = link['href']
                    
                    if url and url.startswith('/'):
                        url = f"https://www.monster.com{url}"
                    
                    if not url:
                        continue
                    
                    # Try to get description
                    desc_elem = card.find(['div', 'p'], class_=re.compile(r'description|summary', re.I))
                    description = self._clean_text(desc_elem.get_text()) if desc_elem else ""
                    
                    jobs.append({
                        'title': title,
                        'company': company,
                        'location': location_text,
                        'url': url,
                        'description': description[:200]
                    })
                except Exception as e:
                    print(f"Error parsing Monster job card: {e}")
                    continue
                    
        except Exception as e:
            print(f"Monster scraping error: {e}")
            
        return jobs

