import argparse
import pathlib
from pydoc import doc
import sys
import time
from bs4 import BeautifulSoup
from bs4.element import PageElement
import requests
import re
import pandas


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


# TODO: Add rows
class DoctorRow:
    def __init__(self, name: str, hours: list[PageElement],  qualifications: list[PageElement], address: PageElement, contact: list[PageElement], extra_details: PageElement | None):
        self.name: str = name
        self.hours: list[PageElement] = hours
        self.qualifications: list[PageElement] = qualifications
        self.address: PageElement = address
        self.contact: list[PageElement] = contact
        self.extra_details: PageElement | None = extra_details

    @staticmethod
    def parse_from_soup(elem: PageElement) -> 'DoctorRow | None':
        doctor_elem = elem.select_one("dd.name")
        qualifications_elem = elem.select_one("dd.qualifikation")
        address_elem = elem.select_one("dd.adresse")
        extra_elem = elem.select_one("dd.detaildaten")

        if doctor_elem is None:
            print("Doctor data not found")
            return None
        elif qualifications_elem is None:
            print("Qualifications data not found")
            return None
        elif address_elem is None:
            print("Address data not found")
            return None
        elif extra_elem is None:
            print("Extra data not found. Ignoring")

        Name = doctor_elem.find_next()
        if Name is None:
            print(doctor_elem)
            sys.exit(1)

        hours = doctor_elem.find_all(class_="termintabelle")
        if len(hours) == 0:
            print("No hours found")
            return None
        Hours = hours


        qualifications = qualifications_elem.find_all(class_="bulletlist")
        match len(qualifications):
            case 0:
                print("No qualifications found")
                return None
            case 1:
                qualifications = qualifications[0]
            case 2:
                print("More qualifications than expected")
                return None
        if qualifications.contents[0].string != "Facharzt / Fachgebiet":
            print(f"Unexpected qualifications header found: {qualifications}")
            return None
        Qualifications = qualifications.contents[1:]

        address = address_elem.select_one(".anschrift-arzt")
        if address is None:
            print("Address not found")
            return None
        Address = address

        contact = list(address_elem.find(string="Kontaktdaten:").parent.next_siblings)
        if contact is None:
            print("Contact not found")
            return None
        Contact = contact

        return DoctorRow(Name, Hours, Qualifications, Address, Contact, extra_elem)

    def produce_dataframe(self) -> pandas.DataFrame | None:
        name = self.name.get_text("\n", strip=True)
        hours = "\n".join([x.get_text("\n", strip=True) for x in self.hours])
        qualifications = "\n".join([x.get_text("\n", strip=True) for x in self.qualifications])
        address = self.address.get_text("\n", strip=True)
        contact = "\n".join([x.get_text("\n", strip=True) for x in self.contact])
        extra_details = "\n".join([x.get_text("\n", strip=True) for x in self.extra_details if x is not None])

        df = pandas.DataFrame(data=[[name, hours, qualifications, address, contact, extra_details]], columns=["Name", "Hours", "Qualifications", "Address", "Contact", "Extra details"])
        return df


def main():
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

    doctors = [DoctorRow.parse_from_soup(x) for x in soup]
    assert len(doctors) == len(soup)
    df = pandas.concat([x.produce_dataframe() for x in doctors])
    print(df)
    df.replace(to_replace=re.compile(r'\n'), value="<br>", inplace=True)
    print(df.to_markdown(index=False))
