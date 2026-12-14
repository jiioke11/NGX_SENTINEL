import feedparser
import os
import time
from dotenv import load_dotenv
from google.genai import errors
from google import genai
import re
import csv
import json

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)
DELAY_SECONDS = 5
LOG_FILE = "ngx_log.csv"

#this strips the article summary from the dictionary of all HTML tags
#returning a cleaned string back out to wherever the function was called.
def clean_html(raw_text):
    return re.sub("<.*?>", "", raw_text)

def mark_seen(link):
    with open("seen_ids.txt", "a") as f:
        f.write(link + "\n")

def log_result(article, result):
    file_exists = os.path.exists(LOG_FILE)

    with open(LOG_FILE, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow(["Date", "Headline", "Summary", "Why it matters", "Sector",
                             "Affected stocks", "Application", "Portfolio action", "Source URL"])

        writer.writerow([
            article['published'],
            article['title'],
            result['summary'],
            result['why_it_matters'],
            result['sector'],
            result['affected_stocks'],
            result['application'],
            result['portfolio_action'],
            article['link']
        ])


def load_holdings():
    with open("holdings.json", "r", encoding="utf-8") as f: #opens holdings.json in read mode.
        return json.load(f) #reads the whole file and turns the JSON text into a Python list of dictionaries, then hands that back.


def format_holdings(holdings): #takes the list load_holdings returns
    holdings_lines = ""

    for h in holdings:
        holdings_lines += f"- {h['name']} ({h['ticker']}) — Sector: {h['sector']}\n"

    return holdings_lines


def format_sector_lines(holdings): #takes the same holdings list as before
    sectors = {} #starts an empty dictionary that'll be filled with the sector-to-tickers mapping

    for h in holdings:
        if h['sector'] not in sectors:
            sectors[h['sector']] = []
        sectors[h['sector']].append(h['ticker'])

    sector_lines = ""

    for sector, tickers in sectors.items():
        sector_lines += f"- {sector} sector news (affects {', '.join(tickers)})\n"

    return sector_lines


def build_prompt(article, holdings_lines, sector_lines):
    clean_summary = clean_html(article['summary'])

    prompt = f"""You are a portfolio-aware financial analyst specializing in the Nigerian Exchange (NGX).

The user holds these stocks:
{holdings_lines}

Analyze this NGX market article:

Headline: {article['title']}
Description: {clean_summary}

Your job:
Decide if this article directly affects any of the user's holdings or their sectors. Consider:
- Direct mention of any held stock
{sector_lines}
- CBN interest rate decisions (affects all banking stocks)
- Inflation or exchange rate shifts (affects all holdings)
- NGX All-Share Index movements

When writing your analysis:
- Use simple plain English as if explaining to a smart beginner investor
- Avoid financial jargon
- Use short real-life analogies where helpful
- Be specific about which of the user's stocks are affected

Respond ONLY with a JSON object. No extra text, no explanation, no markdown, no backticks. Just raw JSON.

If the article IS relevant to the portfolio:
{{
  "relevant": "yes",
  "affected_stocks": "list the specific holdings affected",
  "summary": "2-3 sentence plain English summary of the article",
  "why_it_matters": "1 sentence on what this means for the user's portfolio",
  "sector": "sector affected",
  "application": "2 sentences of practical thinking guidance on what an investor might consider regarding their position. Frame as thinking guidance, not direct buy/sell advice.",
  "portfolio_action": "1 sentence on which specific holding to pay attention to and why"
}}

If NOT relevant to the portfolio:
{{
  "relevant": "no",
  "affected_stocks": "",
  "summary": "",
  "why_it_matters": "",
  "sector": "",
  "application": "",
  "portfolio_action": ""
}}
"""
    return prompt

holdings = load_holdings()
holdings_lines = format_holdings(holdings)
sector_lines = format_sector_lines(holdings)

seen_ids = set()

try:  #about to attempt something that may not work
    with open("seen_ids.txt", "r") as f:
        for line in f:
            seen_ids.add(line.strip())
except FileNotFoundError:
    pass

#feedparser returns a bunch of information then we store it in feed, stored as a dictionary
feed = feedparser.parse("https://nairametrics.com/feed/")

#then we use feed.entries to access the articles it returned
#feed.entries → a LIST of every article in the feed, one item describes on article
# print(feed.entries[0])

new_articles = []

for article in feed.entries:
    link = article['link']
    if link not in seen_ids:
        new_articles.append(article)

print("New articles found:", len(new_articles))

for article in new_articles:
    try:
        prompt = build_prompt(article, holdings_lines, sector_lines)

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )
        time.sleep(DELAY_SECONDS)

        result = json.loads(response.text)

    except (json.JSONDecodeError, TypeError):
        print("Skipped (unreadable response):", article['title'])
        continue

    except errors.APIError as e:
        print("API error, stopping this run:", e)
        break

    print(f"Headline: {article['title']}")
    print(f"Relevant: {result['relevant']}")
    print(f"Summary: {result['summary']}")
    print(f"Why it matters: {result['why_it_matters']}")
    print(f"Sector: {result['sector']}")
    print(f"Affected stocks: {result['affected_stocks']}")
    print(f"Application: {result['application']}")
    print(f"Portfolio action: {result['portfolio_action']}")
    print("-" * 40)

    if result['relevant'].lower() == "yes":
        log_result(article, result)

    mark_seen(article['link']) #saves the link to seen_ids.txt after analysis, one at a time
