"""
CV Parser Service
Extracts text and keywords from uploaded CV files (PDF, DOCX, TXT).
"""
import re
import os
from typing import List, Dict
from django.core.files.uploadedfile import UploadedFile
from django.core.files.base import File
from django.db.models.fields.files import FieldFile

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    from docx import Document
except ImportError:
    Document = None

# Common technical skills and keywords to extract
TECH_SKILLS_PATTERNS = [
    r'\bPython\b', r'\bJava\b', r'\bJavaScript\b', r'\bTypeScript\b',
    r'\bReact\b', r'\bAngular\b', r'\bVue\b', r'\bNode\.?js\b',
    r'\bDjango\b', r'\bFlask\b', r'\bFastAPI\b', r'\bExpress\b',
    r'\bSQL\b', r'\bPostgreSQL\b', r'\bMySQL\b', r'\bMongoDB\b',
    r'\bAWS\b', r'\bAzure\b', r'\bDocker\b', r'\bKubernetes\b',
    r'\bGit\b', r'\bGitHub\b', r'\bGitLab\b', r'\bCI/CD\b',
    r'\bREST\b', r'\bAPI\b', r'\bGraphQL\b',
    r'\bHTML\b', r'\bCSS\b', r'\bBootstrap\b', r'\bTailwind\b',
    r'\bMachine Learning\b', r'\bML\b', r'\bAI\b', r'\bTensorFlow\b',
    r'\bPyTorch\b', r'\bscikit-learn\b', r'\bPandas\b', r'\bNumPy\b',
]

# Common job titles to extract
JOB_TITLE_PATTERNS = [
    r'\bSoftware Engineer\b', r'\bDeveloper\b', r'\bProgrammer\b',
    r'\bData Scientist\b', r'\bData Analyst\b', r'\bMachine Learning Engineer\b',
    r'\bBackend Developer\b', r'\bFrontend Developer\b', r'\bFull Stack Developer\b',
    r'\bDevOps Engineer\b', r'\bQA Engineer\b', r'\bTest Engineer\b',
    r'\bProduct Manager\b', r'\bProject Manager\b', r'\bTechnical Lead\b',
    r'\bSenior Engineer\b', r'\bJunior Engineer\b', r'\bIntern\b',
]


class CVParser:
    """Service for parsing CV files and extracting relevant information."""

    def __init__(self, cv_file):
        """
        Initialize parser with a CV file.
        
        Args:
            cv_file: Django UploadedFile, FieldFile, or file path
        """
        self.cv_file = cv_file
        self.text = ""
        
        # Handle Django FieldFile - get the actual file path
        if isinstance(cv_file, FieldFile):
            self.file_path = cv_file.path
            self.file_name = cv_file.name
            self.is_field_file = True
        elif isinstance(cv_file, (UploadedFile, File)):
            self.file_path = None
            self.file_name = cv_file.name
            self.is_field_file = False
        else:
            # Assume it's a file path string
            self.file_path = cv_file
            self.file_name = os.path.basename(cv_file)
            self.is_field_file = False

    def extract_text(self) -> str:
        """
        Extract text from CV file based on file extension.
        
        Returns:
            Extracted text as string
        """
        file_extension = os.path.splitext(self.file_name)[1].lower()

        if file_extension == '.pdf':
            return self._extract_from_pdf()
        elif file_extension == '.docx':
            return self._extract_from_docx()
        elif file_extension == '.txt':
            return self._extract_from_txt()
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")

    def _extract_from_pdf(self) -> str:
        """Extract text from PDF file."""
        text = ""
        
        # Try pdfplumber first (better extraction)
        if pdfplumber:
            try:
                if self.is_field_file or isinstance(self.cv_file, (UploadedFile, File)):
                    # For FieldFile or UploadedFile, open the file
                    if isinstance(self.cv_file, FieldFile):
                        with self.cv_file.open('rb') as f:
                            with pdfplumber.open(f) as pdf:
                                for page in pdf.pages:
                                    text += page.extract_text() or ""
                    else:
                        self.cv_file.seek(0)
                        with pdfplumber.open(self.cv_file) as pdf:
                            for page in pdf.pages:
                                text += page.extract_text() or ""
                else:
                    # File path
                    with pdfplumber.open(self.file_path) as pdf:
                        for page in pdf.pages:
                            text += page.extract_text() or ""
                if text.strip():
                    return text.strip()
            except Exception as e:
                print(f"pdfplumber extraction failed: {e}")

        # Fallback to PyPDF2
        if PyPDF2:
            try:
                if self.is_field_file or isinstance(self.cv_file, (UploadedFile, File)):
                    if isinstance(self.cv_file, FieldFile):
                        with self.cv_file.open('rb') as f:
                            pdf_reader = PyPDF2.PdfReader(f)
                            for page in pdf_reader.pages:
                                text += page.extract_text() or ""
                    else:
                        self.cv_file.seek(0)
                        pdf_reader = PyPDF2.PdfReader(self.cv_file)
                        for page in pdf_reader.pages:
                            text += page.extract_text() or ""
                else:
                    # File path
                    with open(self.file_path, 'rb') as f:
                        pdf_reader = PyPDF2.PdfReader(f)
                        for page in pdf_reader.pages:
                            text += page.extract_text() or ""
            except Exception as e:
                print(f"PyPDF2 extraction failed: {e}")

        return text.strip()

    def _extract_from_docx(self) -> str:
        """Extract text from DOCX file."""
        if not Document:
            raise ImportError("python-docx is required for DOCX files")

        text = ""
        try:
            if self.is_field_file or isinstance(self.cv_file, (UploadedFile, File)):
                if isinstance(self.cv_file, FieldFile):
                    with self.cv_file.open('rb') as f:
                        doc = Document(f)
                else:
                    self.cv_file.seek(0)
                    doc = Document(self.cv_file)
            else:
                # File path
                doc = Document(self.file_path)
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        except Exception as e:
            raise ValueError(f"Error extracting text from DOCX: {e}")

        return text.strip()

    def _extract_from_txt(self) -> str:
        """Extract text from TXT file."""
        try:
            if self.is_field_file or isinstance(self.cv_file, (UploadedFile, File)):
                if isinstance(self.cv_file, FieldFile):
                    with self.cv_file.open('r', encoding='utf-8') as f:
                        text = f.read()
                else:
                    self.cv_file.seek(0)
                    text = self.cv_file.read().decode('utf-8')
            else:
                # File path
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
        except UnicodeDecodeError:
            # Try different encoding
            try:
                if self.is_field_file or isinstance(self.cv_file, (UploadedFile, File)):
                    if isinstance(self.cv_file, FieldFile):
                        with self.cv_file.open('r', encoding='latin-1') as f:
                            text = f.read()
                    else:
                        self.cv_file.seek(0)
                        text = self.cv_file.read().decode('latin-1')
                else:
                    # File path
                    with open(self.file_path, 'r', encoding='latin-1') as f:
                        text = f.read()
            except Exception as e:
                raise ValueError(f"Error reading text file: {e}")

        return text.strip()

    def normalize_text(self, text: str) -> str:
        """
        Normalize text by converting to lowercase and removing extra whitespace.
        
        Args:
            text: Input text
            
        Returns:
            Normalized text
        """
        # Convert to lowercase
        text = text.lower()
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def extract_skills(self, text: str) -> List[str]:
        """
        Extract technical skills from CV text using pattern matching.
        
        Args:
            text: CV text content
            
        Returns:
            List of detected skills
        """
        skills = set()
        text_lower = text.lower()

        # Match against predefined patterns
        for pattern in TECH_SKILLS_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                skills.add(match.strip())

        # Also look for common skill keywords in context
        skill_keywords = ['experience', 'proficient', 'skilled', 'familiar', 'knowledge']
        for keyword in skill_keywords:
            # Find skills mentioned near these keywords (simple approach)
            pass

        return sorted(list(skills))

    def extract_technologies(self, text: str) -> List[str]:
        """
        Extract technology stack mentioned in CV.
        Alias for extract_skills but can be extended with more specific logic.
        
        Args:
            text: CV text content
            
        Returns:
            List of technologies
        """
        return self.extract_skills(text)

    def extract_job_titles(self, text: str) -> List[str]:
        """
        Extract job titles from CV text.
        
        Args:
            text: CV text content
            
        Returns:
            List of detected job titles
        """
        titles = set()

        for pattern in JOB_TITLE_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                titles.add(match.strip())

        return sorted(list(titles))

    def parse(self) -> Dict:
        """
        Main parsing method that extracts all information from CV.
        
        Returns:
            Dictionary containing parsed data:
            {
                'text': str,
                'normalized_text': str,
                'skills': List[str],
                'technologies': List[str],
                'job_titles': List[str]
            }
        """
        # Extract raw text
        text = self.extract_text()
        normalized_text = self.normalize_text(text)

        # Extract components
        skills = self.extract_skills(text)
        technologies = self.extract_technologies(text)
        job_titles = self.extract_job_titles(text)

        return {
            'text': text,
            'normalized_text': normalized_text,
            'skills': skills,
            'technologies': technologies,
            'job_titles': job_titles
        }

