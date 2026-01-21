"""
Django forms for CV upload and company links upload.
"""
from django import forms
from .models import CV, UploadedCompanyFile


class CVUploadForm(forms.ModelForm):
    """Form for uploading CV files."""
    
    class Meta:
        model = CV
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.docx,.txt',
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].label = 'Upload Your CV'
        self.fields['file'].help_text = 'Supported formats: PDF, DOCX, TXT (Max 10MB)'
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Check file size (10MB limit)
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError("File size cannot exceed 10MB.")
            
            # Validate file extension
            allowed_extensions = ['.pdf', '.docx', '.txt']
            file_extension = file.name.lower().split('.')[-1]
            if f'.{file_extension}' not in allowed_extensions:
                raise forms.ValidationError(
                    f"Invalid file format. Allowed formats: {', '.join(allowed_extensions)}"
                )
        
        return file


class CompanyLinksUploadForm(forms.ModelForm):
    """Form for uploading company links files."""
    
    class Meta:
        model = UploadedCompanyFile
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.xlsx,.xls,.txt',
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['file'].label = 'Upload Company Links File'
        self.fields['file'].help_text = 'CSV, Excel, or TXT file containing company URLs (Max 10MB)'
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Check file size
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError("File size cannot exceed 10MB.")
            
            # Validate file extension
            allowed_extensions = ['.csv', '.xlsx', '.xls', '.txt']
            file_extension = file.name.lower().split('.')[-1]
            if f'.{file_extension}' not in allowed_extensions:
                raise forms.ValidationError(
                    f"Invalid file format. Allowed formats: {', '.join(allowed_extensions)}"
                )
        
        return file


class JobSearchForm(forms.Form):
    """Form for searching jobs on job boards."""
    
    keywords = forms.CharField(
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter job keywords (e.g., Python Developer)',
        })
    )
    
    location = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Location (optional)',
        })
    )
    
    source = forms.ChoiceField(
        choices=[
            ('indeed', 'Indeed'),
            ('linkedin', 'LinkedIn'),
            ('glassdoor', 'Glassdoor'),
            ('monster', 'Monster'),
            ('ziprecruiter', 'ZipRecruiter'),
        ],
        required=True,
        widget=forms.Select(attrs={
            'class': 'form-select',
        })
    )
    
    max_results = forms.IntegerField(
        min_value=1,
        max_value=50,
        initial=20,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
        })
    )

