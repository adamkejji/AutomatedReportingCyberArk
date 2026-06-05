#!/usr/bin/env python3

import http.client
import json
import base64
from pathlib import Path
import os
from datetime import datetime
import argparse


# ==========================================================
# ARGUMENTS
# ==========================================================
def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Download latest CyberArk Owners List report"
    )

    parser.add_argument(
        "--directory",
        required=True,
        help="Directory where the report will be downloaded"
    )

    parser.add_argument(
        "--pvwa",
        required=True,
        help="PVWA hostname (example: pvwa.company.com)"
    )

    parser.add_argument(
        "--ccp",
        required=True,
        help="CCP hostname (example: ccp.company.com)"
    )

    parser.add_argument(
        "--appid",
        required=True,
        help="CyberArk CCP AppID"
    )

    parser.add_argument(
        "--safe",
        required=True,
        help="Safe containing the credential used for authentication"
    )

    parser.add_argument(
        "--object",
        required=True,
        help="Object name of the account stored in CCP"
    )

    return parser.parse_args()


args = parse_arguments()

BASE_DIR = Path(args.directory)
BASE_DIR.mkdir(parents=True, exist_ok=True)
os.chdir(BASE_DIR)

PVWA_HOST = args.pvwa
CCP_HOST = args.ccp
APP_ID = args.appid
SAFE_NAME = args.safe
OBJECT_NAME = args.object


# ==========================================================
# FETCH SECRET
# ==========================================================
def fetch_secret(host, url):
    conn = None

    try:
        conn = http.client.HTTPConnection(host)

        conn.request("GET", url)
        res = conn.getresponse()

        if res.status != 200:
            raise Exception(f"HTTP Error: {res.status} {res.reason}")

        data = json.loads(res.read().decode("utf-8"))
        return data.get("Content")

    except Exception as e:
        print(f"Error fetching secret: {e}")
        return None

    finally:
        if conn:
            conn.close()


# ==========================================================
# AUTHENTICATION
# ==========================================================
def authenticate():

    conn = http.client.HTTPSConnection(PVWA_HOST)

    secret = fetch_secret(
        CCP_HOST,
        f"/AIMWebService/api/Accounts?AppID={APP_ID}&Safe={SAFE_NAME}&Object={OBJECT_NAME}"
    )

    if not secret:
        raise Exception("Failed to retrieve password from CCP")

    payload = json.dumps({
        "username": "username",
        "password": secret
    })

    conn.request(
        "POST",
        "/PasswordVault/API/auth/Cyberark/Logon/",
        payload,
        {"Content-Type": "application/json"}
    )

    response = conn.getresponse()

    token = response.read().decode("utf-8")[1:-1]

    cookies = []

    for header in response.getheaders():
        if header[0].lower() == "set-cookie":
            cookies.append(header[1].split(";")[0])

    cookie_header = "; ".join(cookies)

    conn.close()

    return token, cookie_header


# ==========================================================
# GET REPORT LIST
# ==========================================================
def get_report(token):

    conn = http.client.HTTPSConnection(PVWA_HOST)

    headers = {
        "Authorization": token,
        "Accept": "*/*"
    }

    conn.request(
        "GET",
        "/PasswordVault/API/Reports",
        "",
        headers
    )

    response = conn.getresponse()

    data = json.loads(
        response.read().decode("utf-8")
    )

    conn.close()

    return data


# ==========================================================
# GENERATE REPORT REQUEST
# ==========================================================
def generate_encoded_value(report_name, report_type):

    data_string = (
        f"Safe=PVWAReports"
        f"^@^Folder=Root\\41"
        f"^@^Name={report_name}"
        f"^@^Format=excel"
        f"^@^Type={report_type}"
    )

    return base64.b64encode(
        data_string.encode()
    ).decode()


# ==========================================================
# GET LATEST OWNERS REPORT
# ==========================================================
def get_latest_owners_report(data):

    reports = data.get("reports", [])

    latest_report = None
    latest_time = None

    for report in reports:

        if report.get("name") != "Owners List":
            continue

        created_at = report.get("createdAt")

        if not created_at:
            continue

        created_dt = datetime.fromisoformat(
            created_at.replace("Z", "+00:00")
        )

        if latest_time is None or created_dt > latest_time:
            latest_time = created_dt
            latest_report = report

    if latest_report:
        return (
            latest_report.get("type"),
            latest_report.get("filename")
        )

    return None, None


# ==========================================================
# DOWNLOAD REPORT
# ==========================================================
def download_report(encoded_url, token, cookie):

    conn = http.client.HTTPSConnection(PVWA_HOST)

    headers = {
        "Authorization": token,
        "Cookie": cookie,
        "Accept": "*/*",
        "Content-Type": "text/csv (CSV)",
        "User-Agent": "AutomateReport/1.0.0"
    }

    url = f"/PasswordVault/API/ClassicReports?data={encoded_url}"

    conn.request(
        "GET",
        url,
        "",
        headers
    )

    response = conn.getresponse()

    print("Status:", response.status)
    print("Content-Type:", response.getheader("Content-Type"))

    data = response.read()

    with open("Owners_List.xls", "wb") as file:
        file.write(data)

    print(
        f"Report downloaded successfully to: "
        f"{BASE_DIR / 'Owners_List.xls'}"
    )

    conn.close()


# ==========================================================
# MAIN
# ==========================================================
if __name__ == "__main__":

    token, cookie = authenticate()

    print("Authentication successful")

    report_data = get_report(token)

    report_type, report_name = get_latest_owners_report(report_data)

    if not report_name:
        raise Exception("No Owners List report found")

    print("Latest Type:", report_type)
    print("Latest Filename:", report_name)

    encoded_data = generate_encoded_value(
        report_name,
        report_type
    )

    download_report(
        encoded_data,
        token,
        cookie
    )#!/usr/bin/env python3

import http.client
import json
import base64
from pathlib import Path
import os
from datetime import datetime
import argparse


# ==========================================================
# ARGUMENTS
# ==========================================================
def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Download latest CyberArk Owners List report"
    )

    parser.add_argument(
        "--directory",
        required=True,
        help="Directory where the report will be downloaded"
    )

    parser.add_argument(
        "--pvwa",
        required=True,
        help="PVWA hostname (example: pvwa.company.com)"
    )

    parser.add_argument(
        "--ccp",
        required=True,
        help="CCP hostname (example: ccp.company.com)"
    )

    parser.add_argument(
        "--appid",
        required=True,
        help="CyberArk CCP AppID"
    )

    parser.add_argument(
        "--safe",
        required=True,
        help="Safe containing the credential used for authentication"
    )

    parser.add_argument(
        "--object",
        required=True,
        help="Object name of the account stored in CCP"
    )

    return parser.parse_args()


args = parse_arguments()

BASE_DIR = Path(args.directory)
BASE_DIR.mkdir(parents=True, exist_ok=True)
os.chdir(BASE_DIR)

PVWA_HOST = args.pvwa
CCP_HOST = args.ccp
APP_ID = args.appid
SAFE_NAME = args.safe
OBJECT_NAME = args.object


# ==========================================================
# FETCH SECRET
# ==========================================================
def fetch_secret(host, url):
    conn = None

    try:
        conn = http.client.HTTPConnection(host)

        conn.request("GET", url)
        res = conn.getresponse()

        if res.status != 200:
            raise Exception(f"HTTP Error: {res.status} {res.reason}")

        data = json.loads(res.read().decode("utf-8"))
        return data.get("Content")

    except Exception as e:
        print(f"Error fetching secret: {e}")
        return None

    finally:
        if conn:
            conn.close()


# ==========================================================
# AUTHENTICATION
# ==========================================================
def authenticate():

    conn = http.client.HTTPSConnection(PVWA_HOST)

    secret = fetch_secret(
        CCP_HOST,
        f"/AIMWebService/api/Accounts?AppID={APP_ID}&Safe={SAFE_NAME}&Object={OBJECT_NAME}"
    )

    if not secret:
        raise Exception("Failed to retrieve password from CCP")

    payload = json.dumps({
        "username": "username",
        "password": secret
    })

    conn.request(
        "POST",
        "/PasswordVault/API/auth/Cyberark/Logon/",
        payload,
        {"Content-Type": "application/json"}
    )

    response = conn.getresponse()

    token = response.read().decode("utf-8")[1:-1]

    cookies = []

    for header in response.getheaders():
        if header[0].lower() == "set-cookie":
            cookies.append(header[1].split(";")[0])

    cookie_header = "; ".join(cookies)

    conn.close()

    return token, cookie_header


# ==========================================================
# GET REPORT LIST
# ==========================================================
def get_report(token):

    conn = http.client.HTTPSConnection(PVWA_HOST)

    headers = {
        "Authorization": token,
        "Accept": "*/*"
    }

    conn.request(
        "GET",
        "/PasswordVault/API/Reports",
        "",
        headers
    )

    response = conn.getresponse()

    data = json.loads(
        response.read().decode("utf-8")
    )

    conn.close()

    return data


# ==========================================================
# GENERATE REPORT REQUEST
# ==========================================================
def generate_encoded_value(report_name, report_type):

    data_string = (
        f"Safe=PVWAReports"
        f"^@^Folder=Root\\41"
        f"^@^Name={report_name}"
        f"^@^Format=excel"
        f"^@^Type={report_type}"
    )

    return base64.b64encode(
        data_string.encode()
    ).decode()


# ==========================================================
# GET LATEST OWNERS REPORT
# ==========================================================
def get_latest_owners_report(data):

    reports = data.get("reports", [])

    latest_report = None
    latest_time = None

    for report in reports:

        if report.get("name") != "Owners List":
            continue

        created_at = report.get("createdAt")

        if not created_at:
            continue

        created_dt = datetime.fromisoformat(
            created_at.replace("Z", "+00:00")
        )

        if latest_time is None or created_dt > latest_time:
            latest_time = created_dt
            latest_report = report

    if latest_report:
        return (
            latest_report.get("type"),
            latest_report.get("filename")
        )

    return None, None


# ==========================================================
# DOWNLOAD REPORT
# ==========================================================
def download_report(encoded_url, token, cookie):

    conn = http.client.HTTPSConnection(PVWA_HOST)

    headers = {
        "Authorization": token,
        "Cookie": cookie,
        "Accept": "*/*",
        "Content-Type": "text/csv (CSV)",
        "User-Agent": "AutomateReport/1.0.0"
    }

    url = f"/PasswordVault/API/ClassicReports?data={encoded_url}"

    conn.request(
        "GET",
        url,
        "",
        headers
    )

    response = conn.getresponse()

    print("Status:", response.status)
    print("Content-Type:", response.getheader("Content-Type"))

    data = response.read()

    with open("Owners_List.xls", "wb") as file:
        file.write(data)

    print(
        f"Report downloaded successfully to: "
        f"{BASE_DIR / 'Owners_List.xls'}"
    )

    conn.close()


# ==========================================================
# MAIN
# ==========================================================
if __name__ == "__main__":

    token, cookie = authenticate()

    print("Authentication successful")

    report_data = get_report(token)

    report_type, report_name = get_latest_owners_report(report_data)

    if not report_name:
        raise Exception("No Owners List report found")

    print("Latest Type:", report_type)
    print("Latest Filename:", report_name)

    encoded_data = generate_encoded_value(
        report_name,
        report_type
    )

    download_report(
        encoded_data,
        token,
        cookie
    )