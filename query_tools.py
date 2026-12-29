
import csv
import re
from datetime import datetime


def normalizePlate(plate: str) -> str:
    """
    Normalize a license plate.
    Keep letters, numbers and *, remove other symbols.
    Convert to uppercase.
    """

    return "".join(
        char
        for char in plate.upper()
        if char.isalnum() or char == "*"
    )


def createRecord(row):
    """
    Convert CSV row into a query record.
    """

    return {
        "serialNo": int(row["表單編號"]),
        "subBureau": row["機關"],
        "dept": row["單位"],
        "user": row["使用者"],
        "feature": row["使用功能"],
        "plate": row["填入車號"],
        "startTime": row["查詢時間-起"],
        "endTime": row["查詢時間-訖"],
        "category": int(row["案件類型"])
    }


def getRecordsByPlate(plate: str):
    """
    Search all records by exact normalized license plate.
    """

    records = []

    with open(
        "query_log.csv",
        mode="r",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            if normalizePlate(row["填入車號"]) != normalizePlate(plate):
                continue

            records.append(createRecord(row))

    return {
        "total": len(records),
        "records": records
    }


def getRecordsByPlatePattern(plate_pattern: str):
    """
    Search fuzzy license plate records.

    Only records containing * in the original plate
    are included.

    The * in the search pattern acts as a wildcard.
    Other punctuation and spaces are ignored.
    """

    pattern = normalizePlate(plate_pattern)

    if not pattern:
        return {
            "total": 0,
            "records": []
        }

    # Convert * into a regular expression wildcard.
    regex_pattern = re.escape(pattern).replace(
        r"\*",
        ".*"
    )

    regex = re.compile(
        "^" + regex_pattern + "$"
    )

    records = []

    with open(
        "query_log.csv",
        mode="r",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            original_plate = row["填入車號"]

            # Only search fuzzy query records.
            if "*" not in original_plate:
                continue

            normalized_plate = normalizePlate(
                original_plate
            )

            if regex.fullmatch(normalized_plate):

                records.append(createRecord(row))

    return {
        "total": len(records),
        "records": records
    }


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
        query_start,
        "%Y-%m-%d"
    )

    end = datetime.strptime(
        query_end + " 23:59:59",
        "%Y-%m-%d %H:%M:%S"
    )

    if start > end:
        return {
            "total": 0,
            "records": []
        }

    records = []

    with open(
        "query_log.csv",
        mode="r",
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            # Match normalized plate.
            if normalizePlate(row["填入車號"]) != normalizePlate(plate):
                continue

            record_start = datetime.strptime(
                row["查詢時間-起"],
                "%Y-%m-%d %H:%M:%S"
            )

            record_end = datetime.strptime(
                row["查詢時間-訖"],
                "%Y-%m-%d %H:%M:%S"
            )

            # Check whether two time intervals overlap.
            if (
                record_start <= end
                and record_end >= start
            ):

                records.append(createRecord(row))

    return {
        "total": len(records),
        "records": records
    }
