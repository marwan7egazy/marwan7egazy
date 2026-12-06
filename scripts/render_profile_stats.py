import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path


def streaks(daily, today):
    longest = 0
    run = 0
    previous = None
    for day, count in sorted(daily.items()):
        run = (run + 1 if previous == day - timedelta(days=1) else 1) if count else 0
        longest = max(longest, run)
        previous = day

    day = today if daily.get(today, 0) else today - timedelta(days=1)
    current = 0
    while daily.get(day, 0):
        current += 1
        day -= timedelta(days=1)
    return current, longest


def card(width, height, title, subtitle, icon):
    return f'''
      <rect class="card" x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="17"/>
      <rect x="20" y="19" width="37" height="37" rx="10" fill="#392d1c"/>
      <path transform="translate(29 28)" d="{icon}" fill="none" stroke="#f3b859"
            stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
      <text class="title" x="68" y="35">{title}</text>
      <text class="muted" x="68" y="54">{subtitle}</text>'''


def streak_card(width, total, current, longest):
    panel = card(width, 190, "Contribution streak", "Past 12 months", "M11 0 L3 11 H9 L7 20 L17 8 H11 Z")
    columns = []
    for index, (value, label) in enumerate(((total, "Contributions"), (current, "Current streak"), (longest, "Longest streak"))):
        x = (index + 0.5) * width / 3
        unit = '<tspan class="unit"> d</tspan>' if index == 2 else ""
        columns.append(f'<text class="number" x="{x}" y="123" text-anchor="middle">{value:,}{unit}</text>')
        columns.append(f'<text class="muted" x="{x}" y="169" text-anchor="middle">{label}</text>')

    return panel + f'''
      <path class="grid" d="M{width / 3} 86v73 M{width * 2 / 3} 86v73"/>
      <circle cx="{width / 2}" cy="113" r="33" fill="#2e251a" stroke="#f3b859" stroke-width="2"/>
      {''.join(columns)}'''


def stats_card(width, contributions, profile):
    panel = card(width, 190, "GitHub stats", "Profile totals and past-year activity", "M1 18 H19 M4 14 V9 M10 14 V2 M16 14 V6")
    metrics = (
        ("Commits", contributions["totalCommitContributions"]),
        ("Public repositories", profile["repositories"]["totalCount"]),
        ("Pull requests", contributions["totalPullRequestContributions"]),
        ("Followers", profile["followers"]["totalCount"]),
        ("Code reviews", contributions["totalPullRequestReviewContributions"]),
        ("Issues opened", contributions["totalIssueContributions"]),
    )
    elements = [f'<path class="grid" d="M{width / 2} 75v95"/>']
    for index, (label, value) in enumerate(metrics):
        row, column = divmod(index, 2)
        left = 23 + column * width / 2
        right = width / 2 - 23 + column * width / 2
        y = 94 + 34 * row
        elements.append(f'<circle cx="{left}" cy="{y - 4}" r="2.5" fill="#f3b859"/>')
        elements.append(f'<text class="label" x="{left + 10}" y="{y}">{label}</text>')
        elements.append(f'<text class="metric" x="{right}" y="{y}" text-anchor="end">{value:,}</text>')

    return panel + ''.join(elements)


def activity_chart(width, weeks):
    panel = card(width, 238, "Contribution activity", "Weekly contributions over the past 12 months", "M0 14 H4 L8 5 L12 18 L16 10 H20")
    left, top, bottom = 58, 78, 200
    right = width - 27
    values = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks]
    peak = max(values, default=0)
    step = max(1, math.ceil(peak / 12) * 3)
    ceiling = step * 4
    elements = []
    for index in range(5):
        y = bottom - (bottom - top) * index / 4
        elements.append(f'<path class="grid" d="M{left} {y}H{right}"/>')
        elements.append(f'<text class="axis" x="{left - 10}" y="{y + 4}" text-anchor="end">{step * index:,}</text>')

    if not values:
        return panel + ''.join(elements)

    interval = (right - left) / max(len(values) - 1, 1)
    points = [(left + index * interval, bottom - value / ceiling * (bottom - top)) for index, value in enumerate(values)]
    line = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    elements.append(f'<polygon points="{left},{bottom} {line} {points[-1][0]:.2f},{bottom}" fill="url(#chart-fill)"/>')
    elements.append(f'<polyline points="{line}" fill="none" stroke="#f3b859" stroke-width="2" stroke-linejoin="round"/>')
    intervals = 5 if width > 500 else 3
    for index in sorted({round(i * (len(weeks) - 1) / intervals) for i in range(intervals + 1)}):
        x = left + index * interval
        month = date.fromisoformat(weeks[index]["firstDay"]).strftime("%b")
        elements.append(f'<text class="axis" x="{x:.2f}" y="222" text-anchor="middle">{month}</text>')

    return panel + ''.join(elements)


def render_svg(width, height, title, description, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"
         viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">
  <title id="title">{title}</title>
  <desc id="description">{description}</desc>
  <defs>
    <linearGradient id="chart-fill" x2="0" y2="1">
      <stop stop-color="#f3b859" stop-opacity=".55"/>
      <stop offset="1" stop-color="#f3b859" stop-opacity=".03"/>
    </linearGradient>
  </defs>
  <style>
    text {{font-family:system-ui, sans-serif;fill:#f5efe5}}
    .card {{fill:#181714;stroke:#44382a}}
    .grid {{fill:none;stroke:#352e25}}
    .title {{font-size:19px;font-weight:700}}
    .label,.metric {{font-size:14px}}
    .muted,.axis {{font-size:13px;fill:#c7baaa}}
    .metric,.unit {{fill:#f3b859;font-weight:650}}
    .number {{font-size:30px;font-weight:750}}
    .unit {{font-size:14px}}
  </style>
  {body}
</svg>
'''



def render_graphics(profile):
    contributions = profile["contributionsCollection"]
    calendar = contributions["contributionCalendar"]
    weeks = calendar["weeks"]
    daily = {
        date.fromisoformat(day["date"]): day["contributionCount"]
        for week in weeks for day in week["contributionDays"]
    }
    today = date.fromisoformat(contributions["endedAt"][:10])
    current, longest = streaks(daily, today)
    total = calendar["totalContributions"]
    streak_summary = (
        f"{total:,} contributions in the past year. "
        f"Current streak {current} days. Longest streak {longest} days."
    )

    def summary_cards(width, stats_offset):
        return f"""
          <g>{streak_card(width, total, current, longest)}</g>
          <g transform="translate({stats_offset})">{stats_card(width, contributions, profile)}</g>
        """

    title = "Marwan's GitHub activity"
    full_summary = f"{streak_summary} Includes GitHub statistics and a weekly contributions chart."
    wide_chart = activity_chart(880, weeks)
    compact_chart = activity_chart(432, weeks)
    return {
        "profile-stats.svg": render_svg(
            880, 444, title, full_summary,
            f'{summary_cards(432, "448 0")}<g transform="translate(0 206)">{wide_chart}</g>',
        ),
        "profile-dashboard-mobile.svg": render_svg(
            432, 650, title, full_summary,
            f'{summary_cards(432, "0 206")}<g transform="translate(0 412)">{compact_chart}</g>',
        ),
        "profile-stat-cards.svg": render_svg(
            512, 396, "Contribution streak and GitHub stats", streak_summary,
            summary_cards(512, "0 206"),
        ),
        "profile-activity-chart.svg": render_svg(
            880, 238, "Contribution activity", "Weekly contributions over the past 12 months.", wide_chart,
        ),
        "profile-activity-chart-mobile.svg": render_svg(
            432, 238, "Contribution activity", "Weekly contributions over the past 12 months.", compact_chart,
        ),
    }


if __name__ == "__main__":
    profile = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["data"]["user"]
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    for filename, graphic in render_graphics(profile).items():
        (output / filename).write_text(graphic, encoding="utf-8")
