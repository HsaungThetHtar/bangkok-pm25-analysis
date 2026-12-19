# Make this project yours

Finish these tasks before you put the project on your CV. Interviewers will ask about your choices. Expect about 8–10 hours.

## 1. Get the data and run it (1 hour)

1. Download the Bangkok data yourself, as described in `data/README.md`. Write the station name in the README.
2. Run `python analysis.py`. Your numbers may differ a little from the README if your file covers different dates. Update the README with your own results.

## 2. Read the code (2 hours)

Read `analysis.py` from `main()` downwards, then `queries.sql` one query at a time. Run each query yourself in a SQLite tool such as DB Browser for SQLite, using `data/air.db`.

## 3. Your tasks (4–5 hours)

1. **New SQL question:** which year had the worst single month, and how bad was it?
2. **Weekday check:** `by_weekday` shows slightly cleaner air at weekends. Is the difference big enough to matter? Explain your answer.
3. **Improve the forecast:** add one feature, such as day of the week or yesterday's PM10. Does the F1 score go up? Keep it only if it helps.
4. **Dashboard:** build one page in Power BI, Tableau or Excel from `data/monthly_for_dashboard.csv`. Include a month-by-year view and a yearly total. Add a screenshot to the README.
5. **Rewrite the findings** in your own words.

## 4. Be ready to answer

- **Why is the limit at AQI 107, not 37.5?** The data is in AQI units, not µg/m³.
- **Why split by time, not randomly?** A real forecast only knows the past. Random splits let the model peek at the future.
- **Why look at recall, not just accuracy?** Most days are fine, so a model that always says "fine" looks about 80% accurate but warns nobody.
- **Is a false alarm or a missed warning worse here?** There's no single right answer, but explain your choice.
- **Why did 2022 have so few bad days?** You don't know from this data alone. Weather and rules both play a part, so say what other data you would need.

## 5. Put it on GitHub

Make a repository called `bangkok-pm25-analysis` and commit as you finish each task. Don't upload the WAQI data file. People can download it themselves using `data/README.md`. Keep the AI assistance line in the README and fill in your own part.
