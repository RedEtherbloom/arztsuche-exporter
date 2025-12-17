import argparse
import pathlib
import sys
import time
from bs4 import BeautifulSoup
from bs4.element import PageElement
import requests
import re


offset_re = re.compile(r'offset=[0-9]+')


def download(url: str, dist: list[PageElement]):
    next_page = url

    while next_page is not None:
        site_text = requests.get(next_page).text
        soup = BeautifulSoup(site_text, "html.parser")
        res_list = soup.find_all(class_="resultlist")

        count_res_list = len(res_list)
        if count_res_list >= 2:
            print(f"Expected single res, but got multiple: {count_res_list}")
            return
        elif count_res_list == 0:
            print("No reslist found")
            return

        res_list = res_list[0]
        rows: list[PageElement] = res_list.find_all(class_="resultrow")
        dist.extend(rows)

        next_page = build_next_page_url(next_page, soup.select_one(".next-button.aktiv"))
        # Sleep inbetween pages to keep the traffic low. This tool is intended for fair use and convenience, NOT scraping
        if next_page is not None:
            time.sleep(1)


def build_next_page_url(url: str, next_button: PageElement | None) -> str | None:
    if next_button is None:
        return None
    # Name is a special attribute in bs4, simliar to class
    offset_elem = next_button.parent.find(attrs={"name": "offset"})
    if offset_elem is None:
        return None

    offset = offset_elem["value"]
    return re.sub(offset_re, f"offset={offset}", url)


# TODO: Create
def read_files(files: list[pathlib.Path], dist: list):
    print("This a stub")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="Arztsuche-BW Exporter")
    parser.add_argument('-u', '--url', help="URL to start the parsing from")
    parser.add_argument('-f', '--file', nargs='*', type=list[str], help="File(s) to parse")
    parser.add_argument('-o', '--output', required=True, help="Output file")
    parser.add_argument('-t', '--type', help="Type of output. Ignored/Markdown for now")
    args = parser.parse_args()

    soup = []
    if args.url is not None:
        download(args.url, soup)
    elif args.file is not None:
        read_files(args.file, soup)
    else:
        print("Either URL or files to parse are required")
        sys.exit(1)
