"""
Base scraper class for job board scrapers.
All specific scrapers should inherit from this class.
"""
from abc import ABC, abstractmethod
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
import time


class BaseJobScraper(ABC):
    """Abstract base class for job scrapers."""

    def __init__(self, delay: float = 1.0):
        """
        Initialize scraper with optional delay between requests.
        
        Args:
            delay: Delay in seconds between requests (default: 1.0)
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    @abstractmethod
    def search_jobs(self, keywords: str, location: str = "", max_results: int = 20) -> List[Dict]:
        """
        Search for jobs using keywords.
        
        Args:
            keywords: Search keywords
            location: Location filter (optional)
            max_results: Maximum number of results to return
            
        Returns:
            List of job dictionaries with keys:
            - title: Job title
            - company: Company name
            - location: Job location
            - url: Job URL
            - description: Job description (short)
        """
        pass

    def _make_request(self, url: str, params: Dict = None) -> requests.Response:
        """
        Make HTTP request with error handling and rate limiting.
        
        Args:
            url: URL to request
            params: URL parameters
            
        Returns:
            Response object
        """
        time.sleep(self.delay)  # Rate limiting
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            print(f"Request failed for {url}: {e}")
            raise

    def _parse_html(self, html: str) -> BeautifulSoup:
        """
        Parse HTML content using BeautifulSoup.
        
        Args:
            html: HTML string
            
        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html, 'lxml')

    def _clean_text(self, text: str) -> str:
        """
        Clean extracted text by removing extra whitespace.
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        return ' '.join(text.split())

