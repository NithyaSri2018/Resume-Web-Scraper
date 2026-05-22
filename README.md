# Social Media Scraping & Certificate Validator API

## Features
- **Resume Parsing:** Upload PDF/DOCX resumes to extract contact info, skills, education, experience, projects, and social links.
- **LinkedIn Scraping:** Automatically extracts LinkedIn profile URL from resumes and fetches profile data using Apify.
- **Portfolio, GitHub, Instagram Scraping:** Extracts and analyzes public data from provided URLs/usernames.
- **Certificate Validation:** Validates certificates (Udemy, Coursera, etc.) using Selenium (with robust fallback to requests/BeautifulSoup).
- **API Key Security:** Protects endpoints with API key authentication.

## Endpoints
- `POST /collect-candidate-data` — Upload a resume (PDF/DOCX) and get structured candidate data, including LinkedIn profile scraping.
- `GET /scrape-linkedin?url=...` — Scrape a LinkedIn profile directly by URL (requires APIFY_API_TOKEN).
- `GET /portfolio/scrape-portfolio?url=...` — Scrape a portfolio website for structured data.

## Setup

1. **Clone the repository**

2. **Install dependencies:**
```bash
   # Use Python 3.10 / 3.11 / 3.12
   python3.10 -m venv venv
   .\venv\Scripts\activate        # Windows
   # source venv/bin/activate     # Mac/Linux
   pip install --upgrade pip
   pip install -r requirements.txt
```

3. **Set environment variables:**
   - `APIFY_API_TOKEN` — Your Apify API token (for LinkedIn scraping)
   - `API_KEY` — Your API key for protected endpoints

   Create a `.env` file:
```env
   APIFY_API_TOKEN=your_apify_token_here
   API_KEY=your_api_key_here
```

4. **Run the app:**
```bash
   python -m uvicorn main:app --reload
```

## Example Usage

### Collect Candidate Data
```bash
curl -X POST "http://localhost:8000/collect-candidate-data" \
  -H "accept: application/json" \
  -H "X-API-Key: your_api_key_here" \
  -F "resume_file=@your_resume.pdf"
```

### Scrape LinkedIn Directly
```bash
curl "http://localhost:8000/scrape-linkedin?url=https://www.linkedin.com/in/your-profile/"
```

## Notes
- Chrome and ChromeDriver must be installed and version-compatible for Udemy certificate validation.
- If Selenium fails, the validator falls back to requests/BeautifulSoup automatically.
- All logs are saved in the `logs/` directory.

## License
MIT
