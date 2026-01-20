"""
CV-to-Job Matching Service
Uses TF-IDF vectorization to calculate similarity scores between CV and job descriptions.
"""
from typing import Dict, List, Tuple
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np


class JobMatcher:
    """Service for matching CVs to job descriptions using TF-IDF similarity."""

    def __init__(self, ngram_range: Tuple[int, int] = (1, 2), max_features: int = 5000):
        """
        Initialize matcher with TF-IDF parameters.
        
        Args:
            ngram_range: Range of n-grams to use (default: (1, 2) for unigrams and bigrams)
            max_features: Maximum number of features for TF-IDF (default: 5000)
        """
        self.vectorizer = TfidfVectorizer(
            ngram_range=ngram_range,
            max_features=max_features,
            stop_words='english',
            lowercase=True,
            token_pattern=r'\b[a-zA-Z]{2,}\b'  # Only words with 2+ characters
        )

    def preprocess_text(self, text: str) -> str:
        """
        Preprocess text by removing special characters and normalizing.
        
        Args:
            text: Input text
            
        Returns:
            Preprocessed text
        """
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()

    def extract_keywords(self, text: str, top_n: int = 50) -> List[str]:
        """
        Extract top keywords from text using TF-IDF.
        
        Args:
            text: Input text
            top_n: Number of top keywords to return
            
        Returns:
            List of keywords
        """
        preprocessed = self.preprocess_text(text)
        
        if not preprocessed:
            return []
        
        # Fit and transform
        tfidf_matrix = self.vectorizer.fit_transform([preprocessed])
        
        # Get feature names
        feature_names = self.vectorizer.get_feature_names_out()
        
        # Get scores
        scores = tfidf_matrix.toarray()[0]
        
        # Get top keywords
        top_indices = scores.argsort()[-top_n:][::-1]
        keywords = [feature_names[i] for i in top_indices if scores[i] > 0]
        
        return keywords

    def calculate_similarity(self, cv_text: str, job_description: str) -> float:
        """
        Calculate similarity score between CV and job description (0-1 scale).
        
        Args:
            cv_text: CV text content
            job_description: Job description text
            
        Returns:
            Similarity score between 0 and 1
        """
        preprocessed_cv = self.preprocess_text(cv_text)
        preprocessed_job = self.preprocess_text(job_description)
        
        if not preprocessed_cv or not preprocessed_job:
            return 0.0
        
        # Vectorize both texts
        tfidf_matrix = self.vectorizer.fit_transform([preprocessed_cv, preprocessed_job])
        
        # Calculate cosine similarity
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        
        return float(similarity)

    def find_matching_keywords(self, cv_text: str, job_description: str, threshold: float = 0.3) -> List[str]:
        """
        Find keywords that appear in both CV and job description.
        
        Args:
            cv_text: CV text content
            job_description: Job description text
            threshold: Minimum TF-IDF score threshold for keywords
            
        Returns:
            List of matching keywords
        """
        # Extract keywords from both texts
        cv_keywords = self.extract_keywords(cv_text, top_n=100)
        job_keywords = self.extract_keywords(job_description, top_n=100)
        
        # Find intersection (matching keywords)
        matching = set(cv_keywords) & set(job_keywords)
        
        return sorted(list(matching))

    def match(self, cv_text: str, job_description: str) -> Dict:
        """
        Perform complete matching between CV and job description.
        
        Args:
            cv_text: CV text content
            job_description: Job description text
            
        Returns:
            Dictionary containing:
            - match_score: Float (0-100)
            - similarity: Float (0-1)
            - matching_keywords: List[str]
        """
        # Calculate similarity (0-1)
        similarity = self.calculate_similarity(cv_text, job_description)
        
        # Convert to 0-100 scale
        match_score = similarity * 100
        
        # Find matching keywords
        matching_keywords = self.find_matching_keywords(cv_text, job_description)
        
        return {
            'match_score': round(match_score, 2),
            'similarity': round(similarity, 4),
            'matching_keywords': matching_keywords
        }

