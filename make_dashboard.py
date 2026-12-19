"""Build an Excel dashboard from data/monthly_for_dashboard.csv.

Run analysis.py first, then: python make_dashboard.py
Creates bangkok_dashboard.xlsx. Every number on the Dashboard sheet is an Excel
formula that reads the Data sheet, so the workbook updates if the data changes.
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
FONT = "Arial"
BLUE_FILL = PatternFill("solid", fgColor="257DE0")
LIGHT_FILL = PatternFill("solid", fgColor="EEF4FC")
THIN = Side(style="thin", color="CCCCCC")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def font(size=10, bold=False, color="191919"):
    return Font(name=FONT, size=size, bold=bold, color=color)


def build_data_sheet(wb, df):
    ws = wb.active
    ws.title = "Data"
    headers = ["Year", "Month", "Average AQI", "Days over limit"]
    for col, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=col, value=h)
        c.font, c.fill = font(bold=True, color="FFFFFF"), BLUE_FILL
    for r, row in enumerate(df.itertuples(index=False), 2):
        for col, value in enumerate([int(row.year), int(row.month), float(row.avg_aqi), int(row.days_over_limit)], 1):
            ws.cell(row=r, column=col, value=value).font = font(color="0000FF")  # blue = input data
    for col, width in zip("ABCD", (8, 8, 13, 16)):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "A2"
    return len(df) + 1  # last data row


def build_dashboard(wb, years, last):
    ws = wb.create_sheet("Dashboard", 0)
    ws.sheet_view.showGridLines = False
    D = lambda col: f"Data!${col}$2:${col}${last}"  # a column of the Data sheet

    ws["A1"] = f"Bangkok air quality, {years[0]}\u2013{years[-1]}"
    ws["A1"].font = font(18, True)
    ws["A2"] = "Days when PM2.5 was above Thailand's 24-hour limit of 37.5 \u00b5g/m\u00b3"
    ws["A2"].font = font(10, color="666666")

    # Headline numbers
    kpis = [
        ("Bad days in total", f"=SUM({D('D')})", "0"),
        (f"Bad days in {years[-1]}", f"=SUMIFS({D('D')},{D('A')},{years[-1]})", "0"),
        ("Worst month", f'=TEXT(DATE(INDEX({D("A")},MATCH(MAX({D("C")}),{D("C")},0)),'
                        f'INDEX({D("B")},MATCH(MAX({D("C")}),{D("C")},0)),1),"mmmm yyyy")', "@"),
        ("Worst month's average AQI", f"=MAX({D('C')})", "0.0"),
    ]
    for i, (label, formula, fmt) in enumerate(kpis):
        col = 1 + i * 3
        top = ws.cell(row=4, column=col, value=label)
        val = ws.cell(row=5, column=col, value=formula)
        top.font, val.font = font(9, color="666666"), font(16, True)
        val.number_format = fmt
        val.alignment = Alignment(horizontal="left")
        for r in (4, 5):
            ws.cell(row=r, column=col).fill = LIGHT_FILL

    # Heatmap: years x months
    top = 8
    ws.cell(row=top - 1, column=1, value="Days above the limit, by month").font = font(12, True)
    ws.cell(row=top, column=1, value="Year").font = font(bold=True)
    for m, name in enumerate(MONTHS, 1):
        c = ws.cell(row=top, column=m + 1, value=name)
        c.font, c.alignment = font(bold=True), Alignment(horizontal="center")
    for i, year in enumerate(years, 1):
        r = top + i
        ws.cell(row=r, column=1, value=str(year)).font = font()
        for m in range(1, 13):
            c = ws.cell(row=r, column=m + 1,
                        value=f"=SUMIFS({D('D')},{D('A')},{year},{D('B')},{m})")
            c.font, c.alignment = font(), Alignment(horizontal="center")
            c.number_format = "0;;"  # hide zeros so the bad months stand out
            c.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
    grid = f"B{top + 1}:M{top + len(years)}"
    ws.conditional_formatting.add(grid, ColorScaleRule(
        start_type="num", start_value=0, start_color="FFFFFF",
        end_type="max", end_color="1757AC"))

    # Yearly table (feeds the chart), below the heatmap
    head = top + len(years) + 3
    ws.cell(row=head - 1, column=1, value="Days above the limit, by year").font = font(12, True)
    for col, h in enumerate(["Year", "Bad days", "Avg monthly AQI"], 1):
        c = ws.cell(row=head, column=col, value=h)
        c.font, c.fill = font(bold=True, color="FFFFFF"), BLUE_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[head].height = 40
    for r, year in enumerate(years, head + 1):
        ws.cell(row=r, column=1, value=str(year)).font = font()
        b = ws.cell(row=r, column=2, value=f"=SUMIFS({D('D')},{D('A')},{year})")
        avg = ws.cell(row=r, column=3, value=f"=ROUND(AVERAGEIFS({D('C')},{D('A')},{year}),1)")
        b.font, avg.font, avg.number_format = font(), font(), "0.0"
        b.alignment = avg.alignment = Alignment(horizontal="center")
    end = head + len(years)

    chart = BarChart()
    chart.type, chart.style = "col", 10
    chart.title = "Bad days per year"
    chart.add_data(Reference(ws, min_col=2, min_row=head, max_row=end), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=head + 1, max_row=end))
    chart.legend = None
    chart.series[0].graphicalProperties.solidFill = "257DE0"
    chart.y_axis.majorGridlines = None
    chart.roundedCorners = False
    chart.title.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.height, chart.width = 6.5, 14
    ws.add_chart(chart, f"E{head - 1}")
    top = end  # the source note goes below everything

    note = max(end, head + 13) + 2
    ws.cell(row=note, column=1, value=(
        "Source: World Air Quality Index project (aqicn.org), Bangkok daily data. "
        "A day counts as over the limit at PM2.5 AQI 107 or more (about 37.5 \u00b5g/m\u00b3).")
    ).font = font(9, color="666666")

    ws.column_dimensions["A"].width = 10
    for col in range(2, 14):
        ws.column_dimensions[get_column_letter(col)].width = 8


def main():
    df = pd.read_csv(HERE / "data" / "monthly_for_dashboard.csv").sort_values(["year", "month"])
    years = sorted(df["year"].unique().tolist())
    wb = Workbook()
    last = build_data_sheet(wb, df)
    build_dashboard(wb, years, last)
    out = HERE / "bangkok_dashboard.xlsx"
    wb.save(out)
    print(f"Saved {out.name}: {len(years)} years, {len(df)} months of data")


if __name__ == "__main__":
    main()
