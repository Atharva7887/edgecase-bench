import csv
import io


def parse_csv(text):
    return [row for row in csv.reader(io.StringIO(text, newline=""))]
