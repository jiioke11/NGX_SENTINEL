# NGX Market Sentinel

A Python script that watches Nigerian financial news and flags the stories that affect a stock portfolio you define, explained in plain English.

## What it does

1. Fetches the latest articles from the Nairametrics RSS feed.
2. Skips articles it has already analyzed.
3. Asks an LLM (Google's Gemini) whether each article affects your holdings or their sectors.
4. Prints the analysis and logs the relevant articles to a CSV file.

## Background

This is a Python rebuild of a workflow I first built in Make.com (RSS feed, AI analysis, then a Google Sheets log and Gmail alert). I rebuilt it in Python to understand what the no-code tool was doing for me: remembering which articles it had already seen, parsing structured AI output, and handling API limits.

## How it works

- **RSS ingestion:** `feedparser` reads the feed, and each article arrives as a dictionary.
- **Deduplication:** the links of analyzed articles are saved in `seen_ids.txt`, so the script remembers across runs. A link is saved only after its analysis succeeds, so a failed run never loses an article.
- **Prompt building:** article text is cleaned of HTML and combined with your holdings, loaded from `holdings.json`, into a single prompt.
- **Structured output:** the model replies in JSON, which the script parses into fields such as summary, why it matters and affected stocks.
- **Error handling:** unreadable responses are skipped, and API errors stop the run cleanly. A 5-second pause between requests keeps it under the free tier's limit of 15 requests per minute for the model used.
- **Logging:** relevant articles are appended to `ngx_log.csv`.

## Setup

Tested on Windows with Python 3.13.

1. **Clone the repo and enter the folder**
   ```
   git clone https://github.com/jiioke11/NGX_SENTINEL.git
   cd NGX_SENTINEL
   ```

2. **Create and activate a virtual environment**
   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   On macOS or Linux, activate with `source .venv/bin/activate` instead. If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` first.

3. **Install the dependencies**
   ```
   python -m pip install -r requirements.txt
   ```

4. **Add your Gemini API key.** Get a free key from [Google AI Studio](https://aistudio.google.com), then copy `.env.example` to `.env` and replace the placeholder with your key.

5. **Define your holdings.** Copy `holdings.example.json` to `holdings.json` and edit it to list your own stocks. Spell each sector identically wherever it appears, because holdings are grouped by exact text.

`.env` and `holdings.json` are listed in `.gitignore`, so your key and portfolio stay out of version control.

## Usage

```
python main.py
```

The script prints how many new articles it found, then the analysis for each one. Relevant articles are appended to `ngx_log.csv`. Run it again later to process articles published since.

Notes:
- `seen_ids.txt` and `ngx_log.csv` are created on the first run. Delete `seen_ids.txt` to re-analyze everything.
- Close `ngx_log.csv` in Excel before running, or the script can't write to it.
- Model names change over time. If you get a `404 NOT_FOUND` error, update the model name in `main.py`.

## Example output

Illustrative example of the output format, using the sample holdings in `holdings.example.json`:

```
Headline: S&P Global completes majority stake acquisition of Nigeria's Agusto & Co.
Relevant: yes
Summary: S&P Global, a major international financial data firm, has finalized its purchase of Agusto & Co., Nigeria's leading credit rating agency.
Why it matters: Better credit ratings help banks lend more carefully, which supports a healthier banking sector.
Sector: Banking
Affected stocks: UBA
Application: Think of this as an upgrade to the "health check" banks use before lending. Consider whether it leads to better risk management at the banks you hold.
Portfolio action: Keep an eye on UBA's updates on how it manages credit risk.
```

## Known limitations

- **Manual runs.** There is no scheduler. The RSS feed only holds the 20 newest articles, so if the script isn't run for a few days, older articles drop out before it sees them.
- **The relevance filter is too loose.** In one sample run, 13 of 20 articles were flagged as relevant. Several links were indirect, and in one case the model confused two related companies. Treat results as a starting point and check the source article.
- **One news source.** Only the Nairametrics feed is read.
- **Generic prompt lines.** The sector bullets are generated from your holdings, but the macro lines about interest rates and inflation are fixed text.
- **Free-tier limits.** The model used allows 15 requests per minute on the free tier. Temporary API errors (such as 503 overloads) stop the run, and rerunning is safe.
- **Network failures stop the run with a traceback.** Rerunning is safe, because an article is only marked as seen after its analysis succeeds.
- **Single user.** Holdings live in one local file and results in a CSV, so there is no multi-user support.

## Roadmap

Ideas, roughly in order:

- Tighten the relevance filter to direct, material effects, and measure its precision on a labeled sample.
- Retry with backoff on temporary API and network errors.
- Scheduled runs with alert delivery, as in the original Make.com version (Sheets log and email alerts).
- Additional news sources. Deduplication is already keyed on article links, which are unique across sources.
- Explore features that help newer investors understand the terminology in the news.
- Add automated tests.

## Disclaimer

This project is educational. Its output is general information about news, not investment advice.

## Author

Author: Marvellous Chijioke