# Supply chain monitor

Always-on office dashboard: live tickers, Piramal Pharma quotes (NSE/BSE), supply chain headlines, FDA drug shortages, NWS weather alerts, live TV news and world clocks.

- `index.html` is the whole dashboard.
- `scripts/fetch_news.py` pulls the news feeds into `news.json`.
- `.github/workflows/deploy.yml` refreshes the news every 15 minutes and publishes the site with GitHub Pages.
