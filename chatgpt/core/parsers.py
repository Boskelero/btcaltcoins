# It Recieves content that needs to be cleaned before saved to database.
import re
from bs4 import BeautifulSoup

def parse_content_fields(generated_content):
    """Parse fields from the generated article."""
    print('Parsing article fields... \n', generated_content)

    fields = {
        'slug': '',
        'meta_title': '',
        'meta_description': '',
        'tags': '',
        'title': '',
        'content': '',
    }

    # Regex patterns to capture each field
    patterns = {
        'slug': r'\*\*Slug:\*\* (.+)',
        'meta_title': r'\*\*Meta title:\*\* (.+)',
        'meta_description': r'\*\*Meta description:\*\* (.+)',
        'tags': r'\*\*Tags:\*\* (.+)',
        'title': r'\*\*Title:\*\* (.+)',
        'content': r'\*\*Content:\*\*([\s\S]+)',
    }

    # Extract and populate fields
    for key, pattern in patterns.items():
        match = re.search(pattern, generated_content, re.IGNORECASE)
        if match:
            fields[key] = match.group(1).strip()

    # Clean and normalize the content
    fields['content'] = clean_content(fields['content'])

    # Ensure tags are valid single words
    fields['tags'] = ','.join(re.findall(r'\b\w+\b', fields['tags']))

    # Check critical fields
    critical_fields = ['slug', 'title', 'content']
    if not all(fields[field] for field in critical_fields):
        return None  # Return None if critical fields are missing

    return fields

def clean_content(content):
    """Clean and normalize the content field."""

    # Step 1: Remove leading and trailing code blocks or markers
    content = re.sub(r'^```[a-z]*', '', content).strip()
    content = re.sub(r'```$', '', content).strip()

    # Step 2: Remove any separators (like '---') or unwanted lines
    content = re.sub(r'^---+', '', content, flags=re.MULTILINE).strip()
    content = re.sub(r'^```.*?$', '', content, flags=re.MULTILINE).strip()  # Remove unwanted ``` lines

    # Step 3: Remove trailing unwanted summary lines (like 'This article provides...')
    content = re.sub(r'```.*?(This article provides*?)$', '', content, flags=re.DOTALL).strip()

    # Step 4: Remove leading title if it starts with an <h> tag
    content = re.sub(r'^(<h[1-6]>.*?</h[1-6]>)[\s\n]*', '', content, flags=re.DOTALL).strip()

    # Step 5: Remove trailing title if it ends with an <h> tag
    content = re.sub(r'[\s\n]*(<h[1-6]>.*?</h[1-6]>)$', '', content, flags=re.DOTALL).strip()

    # Step 6: Handle missing or misplaced titles
    if not re.match(r'<h[1-6]>', content):
        match = re.search(r'(^[A-Z][^<\n]+)\n', content)
        if match:
            title_candidate = match.group(1).strip()
            content = f"<h2>{title_candidate}</h2>\n" + content[len(match.group(0)):]

    # Step 7: Use BeautifulSoup to ensure all tags are properly closed
    soup = BeautifulSoup(content, 'html.parser')
    content = str(soup)  # Convert the BeautifulSoup object back to a string

    # Step 8: Remove excessive newlines and spaces
    content = re.sub(r'\n\s*\n', '\n', content).strip()

    return content
