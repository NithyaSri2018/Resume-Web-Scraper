from fastapi import FastAPI, HTTPException, Depends, File, UploadFile, Form, Request, BackgroundTasks, Body
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import logging
import os
from datetime import datetime
import json
from dotenv import load_dotenv
import aiohttp
import asyncio
from github_extractor import fetch_github_profile, GitHubAPIError
from portfolio_scraper import fetch_with_selenium, parse_portfolio, app as portfolio_app
from resume_parser import parse_resume, ResumeParserError
from instagram_scraper import InstagramScraper
from certificate_validator_api import get_certificate_validator
import re
from apify_client import ApifyClient

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

app = FastAPI(
    title="Social Media Scraping API",
    description="API for scraping social media, portfolios, and analyzing candidate data."
)

# Mount the portfolio_scraper app under /portfolio
app.mount("/portfolio", portfolio_app)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API key validation
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    logger.warning("API_KEY not found in environment variables")

# Initialize Instagram scraper
instagram_scraper = None

def get_instagram_scraper():
    global instagram_scraper
    if instagram_scraper is None:
        try:
            instagram_scraper = InstagramScraper(rate_limit=3)
        except Exception as e:
            logger.error(f"Failed to initialize Instagram scraper: {str(e)}")
            return None
    return instagram_scraper

@app.on_event("shutdown")
async def shutdown_event():
    global instagram_scraper
    if instagram_scraper:
        try:
            del instagram_scraper
        except:
            pass
        instagram_scraper = None

async def get_api_key(api_key: str = Depends(api_key_header)):
    if not api_key or api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key

# Models
class CandidateData(BaseModel):
    portfolio_url: Optional[str] = None
    github_username: Optional[str] = None
    instagram_username: Optional[str] = None
    resume_file: Optional[UploadFile] = None

# Routes
@app.post("/collect-candidate-data", dependencies=[Depends(get_api_key)])
async def collect_candidate_data(
    resume_file: UploadFile = File(...)
):
    """Collect and analyze candidate data from multiple sources."""
    try:
        candidate_data = {}
        errors = {}
        warnings = {}
        
        # Initialize variables
        portfolio_url = None
        github_username = None
        instagram_username = None
        linkedin_url = None

        # --- Process resume first to extract URLs and usernames ---
        parsed_resume_data = None
        if resume_file:
            try:
                if not resume_file.filename:
                    errors["resume"] = "No resume file provided"
                elif not resume_file.filename.lower().endswith(('.pdf', '.docx')):
                    errors["resume"] = "Only PDF and DOCX resume files are supported"
                else:
                    content = await resume_file.read()
                    parsed_resume_data = parse_resume(content, resume_file.filename)
                    candidate_data["resume"] = parsed_resume_data

                    # Extract URLs and usernames from resume
                    if parsed_resume_data:
                        if parsed_resume_data.get("portfolio_url"):
                            portfolio_url = parsed_resume_data["portfolio_url"]
                        if parsed_resume_data.get("github_url"):
                            github_username = parsed_resume_data["github_url"].split('/')[-1]  # Extract username from URL
                        if parsed_resume_data.get("instagram_username"):
                            instagram_username = parsed_resume_data["instagram_username"]
                        # Extract LinkedIn profile URL
                        linkedin_pattern = r"https://(www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?"
                        match = re.search(linkedin_pattern, parsed_resume_data.get("text", ""))
                        if match:
                            linkedin_url = match.group(0)

            except Exception as e:
                errors["resume"] = str(e)

        # Process portfolio data if URL was found
        if portfolio_url:
            try:
                html_content = await fetch_with_selenium(portfolio_url)
                if html_content:
                    candidate_data["portfolio"] = parse_portfolio(html_content, portfolio_url)
                else:
                    errors["portfolio"] = "Could not fetch portfolio content"
            except Exception as e:
                errors["portfolio"] = str(e)

        # Process GitHub data if username was found
        if github_username:
            try:
                candidate_data["github"] = await fetch_github_profile(github_username)
            except GitHubAPIError as e:
                errors["github"] = str(e)
            except Exception as e:
                errors["github"] = str(e)

        # Process Instagram data if username was found
        if instagram_username:
            scraper = get_instagram_scraper()
            if not scraper:
                errors["instagram"] = "Failed to initialize Instagram scraper"
            else:
                try:
                    profile_data = scraper.scrape_profile(instagram_username)
                    if "error" in profile_data:
                        errors["instagram"] = profile_data["error"]
                    else:
                        candidate_data["instagram"] = profile_data
                except Exception as e:
                    errors["instagram"] = str(e)

        # Process LinkedIn data if URL was found
        if linkedin_url:
            try:
<<<<<<< HEAD
                api_token = os.getenv("APIFY_API_TOKEN") or "apify_api_AHv4E5fC6XVzWUjwB77SH0Tprwd0ZU0Y9Zpo"
=======
                api_token = os.getenv("APIFY_API_TOKEN")
>>>>>>> 831ebc7777fa68a8a29d96ab18d5cc7ca7b31e24
                if not api_token:
                    errors["linkedin"] = "APIFY_API_TOKEN not set in environment."
                else:
                    client = ApifyClient(api_token)
                    run_input = {"url": linkedin_url}
                    run = client.actor("e1xYKjtHLG2Js5YdC").call(run_input=run_input)
                    results = [item for item in client.dataset(run["defaultDatasetId"]).iterate_items()]
                    if not results:
                        errors["linkedin"] = "No data found for the provided LinkedIn profile."
                    else:
                        candidate_data["linkedin"] = results[0] if len(results) == 1 else results
            except Exception as e:
<<<<<<< HEAD
                logger.error(f"LinkedIn scraping failed: {str(e)}")
=======
>>>>>>> 831ebc7777fa68a8a29d96ab18d5cc7ca7b31e24
                errors["linkedin"] = f"LinkedIn scraping failed: {str(e)}"

        # Process certificate validation if URLs were found in resume
        certificate_urls = []
        if parsed_resume_data and parsed_resume_data.get("certificate_urls"):
            certificate_urls = parsed_resume_data["certificate_urls"]
        
        if certificate_urls:
            try:
                cert_validator = get_certificate_validator()
                if not cert_validator:
                    errors["certificates"] = "Failed to initialize certificate validator"
                else:
                    # Validate all certificate URLs
                    certificate_results = cert_validator.validate_certificates(certificate_urls)
                    candidate_data["certificates"] = certificate_results
                    
                    # Add summary statistics
                    valid_certificates = sum(1 for result in certificate_results.values() 
                                           if result.get("status") == "Valid")
                    total_certificates = len(certificate_results)
                    
                    candidate_data["certificate_summary"] = {
                        "total_certificates": total_certificates,
                        "valid_certificates": valid_certificates,
                        "invalid_certificates": total_certificates - valid_certificates,
                        "validation_rate": (valid_certificates / total_certificates * 100) if total_certificates > 0 else 0
                    }
                    
            except Exception as e:
                errors["certificates"] = str(e)
        else:
            candidate_data["certificates"] = {}
            candidate_data["certificate_summary"] = {
                "total_certificates": 0,
                "valid_certificates": 0,
                "invalid_certificates": 0,
                "validation_rate": 0
            }

        # Add any errors or warnings to the response
        if errors:
            candidate_data["errors"] = errors
        if warnings:
            candidate_data["warnings"] = warnings

        return candidate_data

    except Exception as e:
        logger.error(f"Error in collect_candidate_data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

<<<<<<< HEAD
@app.post("/scrape-linkedin", dependencies=[Depends(get_api_key)])
async def scrape_linkedin(linkedin_url: str = Body(..., embed=True)):
    """Scrape LinkedIn profile using Apify."""
    if not re.match(r"^https://(www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?$", linkedin_url):
        raise HTTPException(status_code=400, detail="Invalid LinkedIn profile URL.")
    try:
        api_token = os.getenv("APIFY_API_TOKEN") or "apify_api_AHv4E5fC6XVzWUjwB77SH0Tprwd0ZU0Y9Zpo"
        client = ApifyClient(api_token)
        run_input = {"url": linkedin_url}
=======
@app.get("/scrape-linkedin")
async def scrape_linkedin_profile(url: str):
    """Scrape LinkedIn profile data using Apify online tool."""
    # Validate LinkedIn URL
    if not re.match(r"^https://(www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?$", url):
        raise HTTPException(status_code=400, detail="Invalid LinkedIn profile URL.")

    # Get API token from environment
    api_token = os.getenv("APIFY_API_TOKEN")
    if not api_token:
        raise HTTPException(status_code=500, detail="APIFY_API_TOKEN not set in environment.")

    try:
        client = ApifyClient(api_token)
        run_input = {"url": url}
>>>>>>> 831ebc7777fa68a8a29d96ab18d5cc7ca7b31e24
        run = client.actor("e1xYKjtHLG2Js5YdC").call(run_input=run_input)
        results = [item for item in client.dataset(run["defaultDatasetId"]).iterate_items()]
        if not results:
            raise HTTPException(status_code=404, detail="No data found for the provided LinkedIn profile.")
        return {"results": results}
    except Exception as e:
<<<<<<< HEAD
        logger.error(f"LinkedIn scraping failed: {str(e)}")
=======
>>>>>>> 831ebc7777fa68a8a29d96ab18d5cc7ca7b31e24
        raise HTTPException(status_code=500, detail=f"LinkedIn scraping failed: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)