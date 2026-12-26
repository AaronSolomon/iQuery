
import csv
from datetime import datetime


def getRecordsByDateRange(
    plate: str,
    query_start: str,
    query_end: str
):
    """
    Search records by plate and date range.

    A record is included if its time interval
    overlaps with the requested time interval.

    Date format: YYYY-MM-DD
    """

    start = datetime.strptime(
        query_start, "%Y-%m-%d"
    )

    end = datetime.strptime(
        query_end + " 23:59:59",
        "%Y-%m-%d %H:%M:%S"
    )

    if start > end:
        return []

    records = []

    with open(
        "query_log.csv",
        mode="r",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            # Match the exact plate
            if row["填入車號"].upper() != plate.upper():
                continue

            record_start = datetime.strptime(
                row["查詢時間-起"],
                "%Y-%m-%d %H:%M:%S"
            )

            record_end = datetime.strptime(
                row["查詢時間-訖"],
                "%Y-%m-%d %H:%M:%S"
            )

            # Check whether two time intervals overlap
            if (
                record_start <= end
                and record_end >= start
            ):

                records.append({
                    "serialNo": int(row["表單編號"]),
                    "subBureau": row["機關"],
                    "dept": row["單位"],
                    "user": row["使用者"],
                    "feature": row["使用功能"],
                    "plate": row["填入車號"],
                    "startTime": row["查詢時間-起"],
                    "endTime": row["查詢時間-訖"],
                    "category": int(row["案件類型"])
                })

    return records
