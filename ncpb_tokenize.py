from openpyxl import load_workbook
import json
import csv
import os

CASE_LIST = 'case.txt'

def getCaseList():
    caseList = []
    if not os.path.exists(CASE_LIST):
        outfile = open(CASE_LIST, 'w')
        print('案件類別(類別號 類別名)', file=outfile)
        outfile.close
    else:
        with open(CASE_LIST, 'r', encoding='utf-8') as infile:
            lines = infile.readlines()
            for i in range(1, len(lines)):
                caseList.append(lines[i].split()[1])
    return caseList

def saveCaseList(aList):
    with open(CASE_LIST, 'w', encoding='utf-8') as outfile:
        print('案件類別(類別號 類別名)', file=outfile)
        i = 0
        for item in aList:
            i += 1
            print(i, item, file=outfile)

caseList = getCaseList()

def caseNumber(case, caseList):
    if case in caseList:
        return caseList.index(case) + 1
    else:
        caseList.append(case)
        return len(caseList)

def rotatePlate(s):
    """Encode a plate"""
    result = ''
    for c in s.upper():
        if c.isalpha():
            # Alphabet: ROT13
            result += chr((ord(c)-65+13) % 26 + 65)
        elif c.isdigit():
            # Digit: rot5
            result += str((int(c) + 5) % 10)
        else:
            result += c
    return result

def xlsToCsv(FN):
    with open('query_log.csv', 'w', encoding='utf-8') as f:
        writer = csv.writer(f)

        wb = load_workbook(FN)
        ws = wb.active

        for idx, row in enumerate(ws.iter_rows(values_only=True), 1):
            modified_row = list(row)

            # Keep header row unchanged (or modify it)
            if idx == 1:
                writer.writerow(modified_row)
            else:
                # Modify plate 
                modified_row[5] = rotatePlate(modified_row[5])
                # Replace case category
                modified_row[8] = caseNumber(modified_row[8], caseList)
                writer.writerow(modified_row)
        return ws.max_row - 1

def main():
    nRow = xlsToCsv('query_log.xlsx')
    print(nRow, "rows uploaded")
    saveCaseList(caseList)

if __name__ == "__main__":
    main() 
