"""Semester dates, which decide how long a regular permit lasts."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Semester:
    name: str
    start: date
    end: date


class SemesterCalendar:
    """Fall: 1 Sep - 31 Jan. Spring: 1 Feb - 30 Jun. Summer: 1 Jul - 31 Aug."""

    def semester_for(self, day: date) -> Semester:
        if day.month >= 9 or day.month == 1:
            year = day.year if day.month >= 9 else day.year - 1
            return Semester(f"Fall {year}", date(year, 9, 1), date(year + 1, 1, 31))
        if day.month <= 6:
            return Semester(f"Spring {day.year}", date(day.year, 2, 1), date(day.year, 6, 30))
        return Semester(f"Summer {day.year}", date(day.year, 7, 1), date(day.year, 8, 31))
