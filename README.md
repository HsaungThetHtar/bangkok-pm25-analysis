# When is Bangkok's air worst?

An analysis of daily PM2.5 air pollution in Bangkok from 2017 to 2025, using Python, SQL, a next-day forecast and an Excel dashboard.

## Findings (2017–2025)

- Bangkok's PM2.5 was above Thailand's 24-hour limit of 37.5 µg/m³ on 634 days in nine years, between 39 and 97 days a year.
- The fewest days were in 2022 (39). The number rose to 82 in 2023, then fell to 61 in both 2024 and 2025.
- December to February is the worst season. In January, 58% of days were over the limit. June to August had none.
- The worst single month was January 2019, with an average AQI of 135.3 (about 49 µg/m³). January 2025 was third.
- The longest run over the limit was 24 days in a row, from 10 January to 2 February 2019.
- A simple model warns of over-limit days a day ahead. It caught 92% of them in 2023–2024, against 72% for the baseline of "tomorrow will be like today". About a third of its warnings were false alarms.
- Weekdays were slightly more polluted than weekends, but adding the weekend to the model did not improve it (F1 stayed at 0.78), so I removed it.

![Excel dashboard](charts/dashboard.png)
![Days over the limit by month](charts/days_over_limit_heatmap.png)

## Method

1. **Clean:** parse dates, turn blank cells into missing values and remove duplicate days.
2. **SQL:** load the data into SQLite and answer the questions in `queries.sql`, including the worst months and the longest streaks of over-limit days.
3. **Forecast:** predict whether tomorrow will be over the limit from today's readings and the time of year. The model is trained on 2016–2022 and tested on 2023–2024, never on random days.
4. **Dashboard:** `make_dashboard.py` builds an Excel workbook whose numbers are formulas, so it updates when the data changes.

## Important: units

The World Air Quality Index (WAQI) publishes PM2.5 as a US EPA **air quality index (AQI)**, not in µg/m³. Thailand's 37.5 µg/m³ limit falls at AQI 106, so this project counts a day as over the limit at **AQI 107 or more**. That boundary is the same on the 2012 and 2024 EPA scales.

## Limits

- The data comes from a single Bangkok monitoring station on WAQI, not an average of the whole city.
- WAQI's daily figure is a summary of that day's readings, not the official 24-hour average used by Thailand's Pollution Control Department.
- WAQI data is not validated and may be corrected later.
- Days with no PM2.5 reading are left out.

## Run it

1. Download the data as described in `data/README.md`.
2. Run:

```
pip install -r requirements.txt
python analysis.py
python make_dashboard.py
```

Data: [World Air Quality Index project](https://aqicn.org/historical/). Limit: Thailand Pollution Control Department, 24-hour PM2.5 standard of 37.5 µg/m³ from June 2023.

## Credits

Built with AI assistance (Claude), which wrote the first version of the code. My own work: downloading and checking the data, extending the analysis to 2025, writing the worst-months SQL query, testing the weekend feature in the forecast, and producing the dashboard.
