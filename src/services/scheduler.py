
from datetime import date, time


class Scheduler:

    TIMEZONE = "America/Sao_Paulo"
    EXECUTION_TIME = time(3, 0)

    @staticmethod
    def get_routines(execution_date: date) -> list[str]:

        routines = []

        is_monday = execution_date.weekday() == 0
        is_first_day = execution_date.day == 1

        if is_monday:
            routines.extend(["552", "507"])

        if is_first_day:
            routines.append("506")

        return routines
