import os
import sys
import re
import logging
import requests
from colorama import Fore, Style, Back
from concurrent.futures import ThreadPoolExecutor, as_completed
import math
from googlesearch import search
# --- ИМПОРТЫ ДЛЯ ИСПРАВЛЕНИЯ GOOGLE DORKING ---
import time
import random
# ---------------------------------------------

# Logger setup
logger = logging.getLogger("monaleak")
logger.setLevel(logging.INFO)
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
logger.addHandler(console_handler)


# Constants
POSTMAN_HOST = "https://www.postman.com"
GLOBAL_SEARCH_ENDPOINT = "/_api/ws/proxy"
GET_REQUEST_ENDPOINT = "/_api/request/"
MAX_SEARCH_RESULTS = 25
MAX_OFFSET = 200

GITHUB_API_URL = "https://api.github.com/search/code"
GITHUB_TOKEN = ""  # GitHub Personal Access Token

# Display a graphical banner
def display_banner():
    banner = f"""
{Fore.CYAN}{Style.BRIGHT}

█ ███▄    █ ▓█████  ▄▄▄▄   ▄▄▄█████▓▓██   ██▓  ██████    ▓█████▓██   ██▓▓█████ 
 ██ ▀█   █ ▓█   ▀ ▓█████▄ ▓  ██▒ ▓▒ ▒██  ██▒▒██    ▒    ▓█   ▀ ▒██  ██▒▓█   ▀ 
▓██  ▀█ ██▒▒███   ▒██▒ ▄██▒ ▓██░ ▒░  ▒██ ██░░ ▓██▄      ▒███    ▒██ ██░▒███   
▓██▒  ▐▌██▒▒▓█  ▄ ▒██░█▀  ░ ▓██▓ ░   ░ ▐██▓░  ▒   ██▒   ▒▓█  ▄  ░ ▐██▓░▒▓█  ▄ 
▒██░   ▓██░░▒████▒░▓█  ▀█▓  ▒██▒ ░   ░ ██▒▓░▒██████▒▒   ░▒████▒ ░ ██▒▓░░▒████▒
░ ▒░   ▒ ▒ ░░ ▒░ ░░▒▓███▀▒  ▒ ░░      ██▒▒▒ ▒ ▒▓▒ ▒ ░   ░░ ▒░ ░  ██▒▒▒ ░░ ▒░ ░
░ ░░   ░ ▒░ ░ ░  ░▒░▒   ░     ░     ▓██ ░▒░ ░ ░▒  ░ ░    ░ ░  ░▓██ ░▒░  ░ ░  ░
   ░   ░ ░    ░    ░    ░   ░       ▒ ▒ ░░  ░  ░  ░        ░   ▒ ▒ ░░     ░   
         ░    ░  ░ ░                ░ ░           ░        ░  ░░ ░        ░  ░
                        ░           ░ ░                        ░ ░            
                                                                      
{Style.RESET_ALL}
"""
    print(banner)

# Improved print_colored function
def print_colored(message, color=Fore.WHITE, background=Back.BLACK, style=Style.NORMAL):
    """
    Prints a message with specified color, background, and style.

    Args:
        message (str): The message to print.
        color (str): The text color (default: Fore.WHITE).
        background (str): The background color (default: Back.BLACK).
        style (str): The text style (default: Style.NORMAL).
    """
    print(f"{style}{color}{background}{message}{Style.RESET_ALL}")

def google_dork_search(search_term, num_results=30):
    """
    Perform Google Dork searches using the googlesearch module.

    Args:
        search_term (str): The search term to use in the dork queries.
        num_results (int): Number of results to fetch for each dork query (default: 30).

    Returns:
        list: A list of URLs from the search results.
    """
    dork_queries = [
        f'site:gist.github.com "{search_term}"',
        f'site:pastebin.com "{search_term}"',
        f'intitle:"GitLab" intext:{search_term}',
    ]

    urls = []
    try:
        for dork_query in dork_queries:
            logger.info(f"Running Google Dork: {dork_query}")
            
            # --- ИСПРАВЛЕНИЕ 2: Добавляем случайную задержку, чтобы избежать 429 ошибки ---
            sleep_time = random.uniform(5, 10)
            print_colored(f"[*] Sleeping for {sleep_time:.2f} seconds to avoid Google block...", Fore.YELLOW)
            time.sleep(sleep_time)
            # --------------------------------------------------------------------------
            
            # Обработка ошибки 429 (Too Many Requests)
            try:
                for url in search(dork_query, num_results=num_results, lang="en"):
                    urls.append(url)
            except Exception as search_error:
                logger.error(f"Google search failed (likely blocked): {str(search_error)}")
            
    except Exception as e:
        logger.error(f"Error during Google Dork search: {str(e)}")
    return urls

def github_search(query, num_results=100):
    """
    Search GitHub for code matching the query using GitHub Search API.

    Args:
        query (str): The search query (e.g., "endpoint language:python").
        num_results (int): Number of results to fetch (default: 50).

    Returns:
        list: A list of dictionaries containing file URLs and repository information.
    """
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    params = {"q": query, "per_page": num_results}

    try:
        response = requests.get(GITHUB_API_URL, headers=headers, params=params)
        if response.status_code == 200:
            items = response.json().get("items", [])
            return [
                {
                    "file_url": item.get("html_url"),
                    "repository": item.get("repository", {}).get("full_name"),
                    "file_name": item.get("name")
                }
                for item in items
            ]
        else:
            logger.error(f"GitHub search failed with status code: {response.status_code}")
    except Exception as e:
        logger.error(f"Error during GitHub search: {str(e)}")
    return []

regex_patterns={
    "Cloudinary": "cloudinary://.*",
    "Firebase URL": ".*firebaseio\\.com",
    "Slack Token": "(?i)xox[a-zA-Z]-[0-9a-zA-Z]{10,48}",
    "Slack Access Token": "(?i)xox[a-zA-Z]-[0-9a-zA-Z]{10,48}",
    "Slack Webhook": "(?i)hooks.slack.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[a-zA-Z0-9]+",
    "RSA private key": "-----BEGIN RSA PRIVATE KEY-----",
    "SSH (DSA) private key": "-----BEGIN DSA PRIVATE KEY-----",
    "SSH (EC) private key": "-----BEGIN EC PRIVATE KEY-----",
    "PGP private key block": "-----BEGIN PGP PRIVATE KEY BLOCK-----",
    "Amazon AWS Access Key ID": "AKIA[0-9A-Z]{16}",
    "Amazon MWS Auth Token": "amzn\\.mws\\.[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    "AWS API Key": "AKIA[0-9A-Z]{16}",
    "Facebook Access Token": "EAACEdEose0cBA[0-9A-Za-z]+",
    "Facebook OAuth": "[f|F][a|A][c|C][e|E][b|B][o|O][o|O][k|K].*['|\"][0-9a-f]{32}['|\"]",
    "GitHub": "[g|G][i|I][t|T][h|H][u|U][b|B].*['|\"][0-9a-zA-Z]{35,40}['|\"]",
    "Generic API Key": "[a|A][p|P][i|I][_]?[k|K][e|E][y|Y].*['|\"][0-9a-zA-Z]{32,45}['|\"]",
    "Generic Secret": "[s|S][e|E][c|C][r|R][e|E][t|T].*['|\"][0-9a-zA-Z]{32,45}['|\"]",
    "Google API Key": "AIza[0-9A-Za-z\\-_]{35}",
    "Google Cloud Platform OAuth": "[0-9]+-[0-9A-Za-z_]{32}\\.apps\\.googleusercontent\\.com",
    "Google Drive OAuth": "[0-9]+-[0-9A-Za-z_]{32}\\.apps\\.googleusercontent\\.com",
    "Google (GCP) Service-account": "\"type\": \"service_account\"",
    "Google Gmail OAuth": "[0-9]+-[0-9A-Za-z_]{32}\\.apps\\.googleusercontent\\.com",
    "Google OAuth Access Token": "ya29\\.[0-9A-Za-z\\-_]+",
    "Google YouTube OAuth": "[0-9]+-[0-9A-Za-z_]{32}\\.apps\\.googleusercontent\\.com",
    "Heroku API Key": "[h|H][e|E][r|R][o|O][k|K][u|U].*[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}",
    "MailChimp API Key": "[0-9a-f]{32}-us[0-9]{1,2}",
    "Mailgun API Key": "key-[0-9a-zA-Z]{32}",
    "Password in URL": "[a-zA-Z]{3,10}://[^/\\s:@]{3,20}:[^/\\s:@]{3,20}@.{1,100}[\"'\\s]",
    "PayPal Braintree Access Token": "access_token\\$production\\$[0-9a-z]{16}\\$[0-9a-f]{32}",
    "Picatic API Key": "sk_live_[0-9a-z]{32}",
    "Stripe API Key": "sk_live_[0-9a-zA-Z]{24}",
    "Stripe Restricted API Key": "rk_live_[0-9a-zA-Z]{24}",
    "Square Access Token": "sq0atp-[0-9A-Za-z\\-_]{22}",
    "Square OAuth Secret": "sq0csp-[0-9A-Za-z\\-_]{43}",
    "Twilio API Key": "SK[0-9a-fA-F]{32}",
    "Twitter Access Token": "[t|T][w|W][i|I][t|T][t|T][e|E][r|R].*[1-9][0-9]+-[0-9a-zA-Z]{40}",
    "Twitter OAuth": "[t|T][w|W][i|I][t|T][t|T][e|E][r|R].*['|\"][0-9a-zA-Z]{35,44}['|\"]",
    "Discord Token": "\\b[MN][A-Za-z0-9]{23}\\.[A-Za-z0-9_-]{6}\\.[A-Za-z0-9_-]{27}\\b",
    "Telegram Bot Token": "\\b\\d{9}:[A-Za-z0-9_-]{35}\\b",
    "GitHub Token": "\\bghp_[A-Za-z0-9_]{36}\\b",
    "FCM Token": "\\bAAAA[A-Za-z0-9_-]{7}:[A-Za-z0-9_-]{140}\\b",
    "JWT Token": "\\beyJ[A-Za-z0-9-_=]+?\\.[A-Za-z0-9-_=]+\\.?[A-Za-z0-9-_.+/=]*\\b",
    "SAML Token": "<saml:Assertion.*?</saml:Assertion>",
    "SAML Response": "<samlp:Response.*?</samlp:Response>",
    "SAML Assertion": "<saml:Assertion.*?</saml:Assertion>",
    "SAML Signature": "<ds:Signature.*?</ds:Signature>",
    "SAML Encrypted Assertion": "<saml:EncryptedAssertion.*?</saml:EncryptedAssertion>",
    "SAML Encrypted Key": "<xenc:EncryptedKey.*?</xenc:EncryptedKey>",
    "SAML Encrypted Data": "<xenc:EncryptedData.*?</xenc:EncryptedData>",
    "SAML Encrypted Key Name": "<xenc:KeyName.*?</xenc:KeyName>",
    "SAML Encrypted Key Value": "<xenc:CipherValue.*?</xenc:CipherValue>",
    "SAML Encrypted Key Algorithm": "<xenc:EncryptionMethod.*?</xenc:EncryptionMethod>",
    "JWT Header": '{"alg":"[A-Za-z0-9\\-_]+","typ":"JWT"}',
    "JWT Payload": '{"sub":"[A-Za-z0-9\\-_]+","iat":\\d+,"exp":\\d+}',
    "OAuth2 Access Token": "\\bya29\\.[0-9A-Za-z\\-_]+\\b",
    "Basic Auth Credentials": "\\bbasic [A-Za-z0-9=:_\\+\\/\\-]{5,100}\\b",
    "Bearer Auth Token": "\\bbearer [A-Za-z0-9_\\-\\.=:_\\+\\/]{5,100}\\b",
    "Session ID": "\\bsession_id=[0-9A-Za-z]{32}\\b",
    "Session Token": "\\bsession_token=[0-9A-Za-z]{32}\\b",
    "Cookie Value": "(?<=Set-Cookie:\\s)[^;]+",
    "MongoDB Connection String": "\\bmongodb(\\+srv)?:\\/\\/[^\\s]+\\b",
    "MongoDB URI": "\\bmongodb:\\/\\/[^\\s]+\\b",
    "MongoDB Atlas Connection String": "\\bmongodb\\+srv:\\/\\/[^\\s]+\\b",
    "PostgreSQL Connection String": "\\bpostgresql:\\/\\/[^\\s]+\\b",
    "PostgreSQL URI": "\\bpostgres:\\/\\/[^\\s]+\\b",
    "MySQL Connection String": "\\bmysql:\\/\\/[^\\s]+\\b",
    "Redis Connection String": "\\bredis:\\/\\/[^\\s]+\\b",
    "FTP Connection String": "\\bftp:\\/\\/[^\\s]+\\b",
    "SFTP Connection String": "\\bsftp:\\/\\/[^\\s]+\\b",
    "SSH Connection String": "\\bssh:\\/\\/[^\\s]+\\b",
    "SQL Server Connection String": "\\bsqlserver:\\/\\/[^\\s]+\\b",
    "SQLite Connection String": "\\bsqlite:\\/\\/[^\\s]+\\b",
    "Oracle Connection String": "\\boracle:\\/\\/[^\\s]+\\b",
    "Cassandra URI": "\\bcassandra:\\/\\/[^\\s]+\\b",
    "Cassandra Connection String": "\\bcassandra:\\/\\/[^\\s]+\\b",
    "Azure Storage Account Key": "\\b[A-Za-z0-9+\\/]{88}==\\b",
    "Azure Storage Connection String": "\\bStorageAccountName=[A-Za-z0-9]+;AccountKey=[A-Za-z0-9+\\/=]+;\\b",
    "Google Cloud Service Account Key": "\"private_key\":\\s*\"-----BEGIN PRIVATE KEY-----[A-Za-z0-9\\\\n\\/+=]*-----END PRIVATE KEY-----\"",
    "DigitalOcean Token": "\\bdo_[A-Fa-f0-9]{64}\\b",
    "Linode Personal Access Token": "\\blinode_[A-Za-z0-9-_]{64}\\b",
    "Email Address": "\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\\b",
    "IPv4 Address": "\\b(?:(?:25[0-5]|2[0-4]\\d|[01]?\\d?\\d)\\.){3}(?:25[0-5]|2[0-4]\\d|[01]?\\d?\\d)\\b",
    "JSON Web Token": "\\bey[A-Za-z0-9-_=]+\\.[A-Za-z0-9-_=]+\\.[A-Za-z0-9-_.+/=]*\\b",
    "UUID": "\\b[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\\b",
    "Password in Code": r"(?i)(?:password|secret|passwd|pwd|contraseña|passwort|motdepasse|senha|hasło|пароль|رمزعبور|clave|parola)\s*[:=]+\s*[^\s]+"
}
def check_regex(data, regex_patterns):
    """
    Scans the given data for matches against a set of regex patterns.

    Args:
        data (str): The input data to scan.
        regex_patterns (dict): A dictionary of regex patterns where keys are pattern names.

    Returns:
        list: A list of tuples containing the pattern name and the matched content.
    """
    matches = []
    for pattern_name, pattern in regex_patterns.items():
        matches.extend([(pattern_name, match) for match in re.findall(pattern, data)])
    return matches

def process_url(url, regex_patterns):
    """
    Fetches the content of a URL and scans it for sensitive data using regex patterns.

    Args:
        url (str): The URL to process.
        regex_patterns (dict): A dictionary of regex patterns to scan for.

    Returns:
        list: A list of matches found in the URL content.
    """
    if not url.startswith("http"):
        logger.error(f"Invalid URL: {url}. Expected a valid HTTP/HTTPS URL.")
        return []

    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return check_regex(response.text, regex_patterns)
        else:
            logger.error(f"Failed to fetch URL {url}. HTTP status code: {response.status_code}")
    except Exception as e:
        logger.error(f"Error processing URL {url}: {str(e)}")
    return []

def fetch_urls_and_descriptions_swagger(search_term):
    """
    Fetches API URLs and descriptions from SwaggerHub based on a search term.

    Args:
        search_term (str): The term to search for in SwaggerHub.

    Returns:
        list: A list of dictionaries containing API URLs and descriptions.
    """
    base_url = "https://app.swaggerhub.com/apiproxy/specs?sort=BEST_MATCH&order=DESC&query={}&page={}&limit=100"  # Limit set to 100
    apis = []
    try:
        session = requests.Session()
        page = 0
        total_apis = None  # Initialize total_apis to None
        results = []  # To store results for saving to a file

        while True:
            response = session.get(base_url.format(search_term, page), headers={"accept": "application/json"})
            if response.status_code != 200:
                logger.error(f"SwaggerHub API request failed with status code: {response.status_code}")
                break

            data = response.json()
            if total_apis is None:
                total_apis = int(data.get("totalCount", 0))  # Fetch totalCount only once
                if total_apis == 0:
                    logger.warning("No APIs found on SwaggerHub for the given search term.")
                    break

            if not data.get("apis"):
                logger.info("No more APIs to fetch from SwaggerHub.")
                break  # Exit loop if no more results

            logger.info(f"Fetched {len(data['apis'])} APIs from page {page + 1} of SwaggerHub.")
            for api in data.get("apis", []):
                description = api.get("description", "No description provided.")
                for prop in api.get("properties", []):
                    if "url" in prop:
                        api_data = {"url": prop["url"], "description": description}
                        apis.append(api_data)
                        # Print each API to the terminal
                        print_colored(f"[SwaggerHub API] URL: {api_data['url']}", Fore.CYAN)
                        print_colored(f"[SwaggerHub API] Description: {api_data['description']}", Fore.WHITE)
                        # Add to results for saving
                        results.append(f"URL: {api_data['url']}\nDescription: {api_data['description']}\n")

            page += 1  # Move to the next page
            if len(apis) >= total_apis:
                logger.info("Fetched all available APIs from SwaggerHub.")
                break

        # Save results to a file
        output_dir = "results"
        os.makedirs(output_dir, exist_ok=True)
        filename = f"swagger_results_{search_term}.txt".replace(" ", "_")
        filepath = os.path.join(output_dir, filename)
        
        save_results_to_file(filepath, results)
        print_colored(f"\n[+] SwaggerHub results saved to {filename}", Fore.MAGENTA)

        logger.info(f"Total APIs fetched from SwaggerHub: {len(apis)}")
    except Exception as e:
        logger.error(f"Error connecting to SwaggerHub: {str(e)}")
        print_colored(f"Error connecting to SwaggerHub: {str(e)}", Fore.RED)
    return apis

def fetch_postman_explore(search_term):
    """
    Fetches API data from Postman Explore based on a search term and checks for sensitive data.

    Args:
        search_term (str): The term to search for in Postman Explore.

    Returns:
        list: A list of flattened API data from Postman Explore.
    """
    logger.info(f"Searching Postman Explore for term: '{search_term}'")
    session = requests.Session()

    try:
        response = session.post(
            POSTMAN_HOST + GLOBAL_SEARCH_ENDPOINT,
            json=format_search_request_body(search_term, 0, MAX_SEARCH_RESULTS)
        )
        if response.status_code != 200:
            logger.error(f"Postman Explore search failed with status code: {response.status_code}")
            return []

        data = response.json().get("data", [])
        apis = []
        for item in data:
            document = item.get("document", {})
            url = document.get("url", "")
            base_url = document.get("baseUrl", "")
            publisher_handle = document.get("publisherHandle", "unknown-publisher")
            workspace_slug = document.get("workspaces", [{}])[0].get("slug", "unknown-workspace")
            request_id = document.get("id", "")

            # Resolve {{baseUrl}} placeholders
            if "{{baseUrl}}" in url:
                if base_url:
                    url = url.replace("{{baseUrl}}", base_url)
                else:
                    logger.warning(f"Unresolved placeholder in URL: {url}")
                    continue

            real_url = f"https://www.postman.com/{publisher_handle}/{workspace_slug}/request/{request_id}/{url}" if url else "N/A"

            sensitive_data = {}
            if real_url != "N/A":
                sensitive_data = fetch_request_details(real_url, session)

            if url:
                apis.append({
                    "id": request_id,
                    "url": url,
                    "explore_url": real_url,
                    "name": document.get("name", "No name provided"),
                    "description": document.get("description", "No description provided"),
                    "publisher": document.get("publisherName", "Unknown Publisher"),
                    "sensitive_data": sensitive_data
                })
            else:
                logger.warning(f"No valid URL found for document ID: {request_id}")

        if not apis:
            logger.warning("No valid APIs found in Postman Explore results.")
        return apis
    except requests.exceptions.RequestException as e:
        logger.error(f"Error connecting to Postman Explore: {str(e)}")
        return []

def fetch_request_details(explore_url, session):
    """
    Fetches details of a Postman request.

    Args:
        explore_url (str): The Postman Explore URL.
        session (requests.Session): The session object for making requests.

    Returns:
        dict: A dictionary containing the URL and explore URL.
    """
    try:
        response = session.get(explore_url, timeout=10)
        if response.status_code != 200:
            logger.warning(f"Failed to fetch details from Explore URL: {explore_url} (HTTP {response.status_code})")
            return {"error": "Failed to fetch details"}

        return {"url": explore_url, "explore_url": explore_url}
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching request details from {explore_url}: {str(e)}")
        return {"error": str(e)}

def format_search_request_body(keyword, offset, size):
    """
    Formats the request body for Postman Explore API search.

    Args:
        keyword (str): The search keyword.
        offset (int): The offset for pagination.
        size (int): The number of results to fetch.

    Returns:
        dict: The formatted request body.
    """
    return {
        "service": "search",
        "method": "POST",
        "path": "/search-all",
        "body": {
            "queryIndices": ["runtime.request"],
            "queryText": keyword,
            "size": size,
            "from": offset,
            "requestOrigin": "srp",
            "mergeEntities": "true",
            "nonNestedRequests": "true"
        }
    }

def parse_search_response(response):
    """
    Parses the response from Postman Explore API search.

    Args:
        response (requests.Response): The API response.

    Returns:
        set: A set of request IDs extracted from the response.
    """
    ids = set()
    data = response.json().get("data", [])
    for item in data:
        request_id = item.get("document", {}).get("id")
        if request_id:
            ids.add(request_id)
    return ids

def flatten_postman_request(request_data):
    """
    Flattens the Postman request data into a simplified dictionary.

    Args:
        request_data (dict): The raw request data from Postman.

    Returns:
        dict: A flattened dictionary containing key details of the request.
    """
    request_id = request_data.get("id", "")
    if not request_id:
        logger.warning("Request ID is missing in the Postman data.")
        return {}

    return {
        "id": request_id,
        "url": request_data.get("url", ""),
        "method": request_data.get("method", ""),
        "auth": request_data.get("auth", {}),
        "queryParams": request_data.get("queryParams", []),
        "headerData": request_data.get("headerData", []),
        "data": request_data.get("data", []),
        "description": request_data.get("description", ""),
        "name": request_data.get("name", ""),
        "explore_url": f"{POSTMAN_HOST}/collections/{request_id}"  # Corrected Postman Explore URL
    }

def validate_postman_url(url):
    """
    Validates if a Postman Explore URL is accessible.

    Args:
        url (str): The Postman Explore URL to validate.

    Returns:
        bool: True if the URL is accessible, False otherwise.
    """
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return True
        else:
            logger.warning(f"Postman Explore URL validation failed with status code: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error validating Postman Explore URL {url}: {str(e)}")
        return False

def save_results_to_file(filename, results):
    """
    Saves the results to a file.

    Args:
        filename (str): The name of the file to save the results.
        results (list): The results to save.
    """
    try:
        with open(filename, "w", encoding="utf-8") as file:
            for result in results:
                file.write(f"{result}\n")
        logger.info(f"Results saved to {filename}")
    except Exception as e:
        logger.error(f"Error saving results to file {filename}: {str(e)}")

def scan_urls_for_sensitive_data(urls, regex_patterns):
    """
    Sends requests to URLs and detects sensitive data using regex patterns.

    Args:
        urls (list): List of URLs to scan.
        regex_patterns (dict): Dictionary of regex patterns to scan for.

    Returns:
        dict: Dictionary containing URLs and detected sensitive data matches.
    """
    results = {}
    skipped_domains = set()

    def process_url(url):
        # Local results list for the thread
        thread_matches = []
        
        try:
            # Extract domain robustly
            try:
                domain = url.split("//")[-1].split("/")[0].split(":")[0] 
            except IndexError:
                domain = "unknown"
            
            if domain in skipped_domains:
                print_colored(f"[!] Skipping domain {domain} due to previous 429 errors.", Fore.YELLOW)
                return

            print_colored(f"[+] Sending request to {url}...", Fore.CYAN)
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                print_colored(f"[+] Successfully fetched content from {url}.", Fore.GREEN)
                thread_matches = check_regex(response.text, regex_patterns)
                if thread_matches:
                    print_colored(f"[!] Sensitive data found in {url}:", Fore.RED)
                    for match in thread_matches:
                        print_colored(f"    - {match[0]}: {match[1]}", Fore.RED)
                else:
                    print_colored(f"[!] No sensitive data found in {url}.", Fore.YELLOW)
            elif response.status_code == 429:
                print_colored(f"[!] Received 429 error for domain {domain}. Skipping further requests.", Fore.YELLOW)
                skipped_domains.add(domain)
            else:
                print_colored(f"[!] Failed to access {url} (HTTP {response.status_code}).", Fore.RED)
        except Exception as e:
            print_colored(f"[!] Error while processing {url}: {str(e)}", Fore.RED)
        
        # Safely update shared results dictionary (requires synchronization in a production script, 
        # but for this usage, simple assignment after processing is often enough or can be merged 
        # outside the thread pool. For simplicity and readability, we'll return results to main thread)
        return url, thread_matches

    # Collect all futures and process results in the main thread
    futures = []
    with ThreadPoolExecutor(max_workers=30) as executor:
        futures = [executor.submit(process_url, url) for url in urls if url.startswith("http")]
        
        for future in as_completed(futures):
            try:
                url, thread_matches = future.result()
                if thread_matches:
                    results[url] = thread_matches
            except Exception as e:
                logger.error(f"Error processing thread result: {str(e)}")


    return results

def generate_html_report(search_term, all_results, sensitive_data_results, filepath):
    """
    Generates a beautiful HTML report from the scan results.
    """
    # Helper function to generate HTML list items
    def generate_list_items(items):
        html = "<ul>"
        for item in items:
            html += f"<li>{item}</li>"
        html += "</ul>"
        return html

    # Build Swagger HTML
    swagger_html = ""
    if all_results['swagger']:
        for api in all_results['swagger']:
            swagger_html += f"""
                <div class="result-item">
                    <strong>URL:</strong> <a href="{api.get('url', 'N/A')}" target="_blank">{api.get('url', 'N/A')}</a><br>
                    <strong>Description:</strong> {api.get('description', 'No description provided')}
                </div>
            """
    else:
        swagger_html = "<p class='no-results'>No public APIs found on SwaggerHub.</p>"

    # Build Postman HTML
    postman_html = ""
    if all_results['postman']:
        for api in all_results['postman']:
            postman_html += f"""
                <div class="result-item">
                    <strong>Name:</strong> {api.get('name', 'N/A')}<br>
                    <strong>Base URL:</strong> {api.get('url', 'N/A')}<br>
                    <strong>Postman Explore:</strong> <a href="{api.get('explore_url', 'N/A')}" target="_blank">{api.get('explore_url', 'N/A')}</a>
                </div>
            """
    else:
        postman_html = "<p class='no-results'>No public collections found on Postman Explore.</p>"

    # Build Google Dork HTML
    dork_html = ""
    if all_results['dork']:
        for url in all_results['dork']:
            dork_html += f"""
                <div class="result-item">
                    <a href="{url}" target="_blank">{url}</a>
                </div>
            """
    else:
        dork_html = "<p class='no-results'>No interesting results from Google Dorking.</p>"

    # Build GitHub HTML
    github_html = ""
    if all_results['github']:
        for result in all_results['github']:
            github_html += f"""
                <div class="result-item">
                    <strong>Repository:</strong> {result['repository']}<br>
                    <strong>File:</strong> {result['file_name']}<br>
                    <strong>URL:</strong> <a href="{result['file_url']}" target="_blank">{result['file_url']}</a>
                </div>
            """
    else:
        github_html = "<p class='no-results'>No code snippets found on GitHub.</p>"


    # Build Sensitive Data Scan HTML
    sensitive_html = ""
    total_secrets = 0
    if sensitive_data_results:
        sensitive_html = "<h3>VULNERABLE ENDPOINTS AND SECRETS FOUND</h3>"
        for url, matches in sensitive_data_results.items():
            total_secrets += len(matches)
            match_list = ""
            for name, content in matches:
                match_list += f"""
                    <li>
                        <strong class='secret-name'>{name}:</strong> <code class='secret-content'>{content}</code>
                    </li>
                """
            sensitive_html += f"""
                <div class="sensitive-item">
                    <h4><span class='icon'>⚠️</span> URL: <a href="{url}" target="_blank">{url}</a></h4>
                    <ul>{match_list}</ul>
                </div>
            """
    else:
        sensitive_html = "<p class='no-results'>No sensitive data was found in the fetched content.</p>"

    # --- FINAL HTML STRUCTURE ---
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MonaLeak Scan Report: {search_term}</title>
    <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;700&display=swap" rel="stylesheet">
    <style>
        body {{ font-family: 'Roboto', sans-serif; background-color: #f4f7f6; color: #333; margin: 0; padding: 0; }}
        .header {{ background-color: #3f51b5; color: white; padding: 30px; text-align: center; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
        .header h1 {{ margin: 0; font-weight: 700; font-size: 2.5em; }}
        .summary {{ background-color: #e8eaf6; color: #3f51b5; padding: 20px; text-align: center; border-bottom: 3px solid #3f51b5; }}
        .summary p {{ margin: 5px 0; font-size: 1.1em; font-weight: 500; }}
        .container {{ width: 90%; max-width: 1200px; margin: 30px auto; padding: 20px; }}
        .section {{ background-color: #fff; padding: 25px; margin-bottom: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }}
        .section h2 {{ color: #3f51b5; border-bottom: 2px solid #3f51b5; padding-bottom: 10px; margin-top: 0; }}
        .section h3 {{ color: #d32f2f; border-bottom: 1px solid #d32f2f; padding-bottom: 5px; margin-top: 20px; }}
        .result-item {{ border: 1px solid #eee; padding: 15px; margin-bottom: 10px; border-radius: 5px; background-color: #fafafa; }}
        .result-item a {{ color: #1976d2; text-decoration: none; }}
        .result-item a:hover {{ text-decoration: underline; }}
        .no-results {{ color: #757575; font-style: italic; padding: 10px; background-color: #ffe0b2; border: 1px dashed #ff9800; border-radius: 4px; }}
        
        /* Sensitive Data Styling */
        .sensitive-item {{ border: 2px solid #d32f2f; padding: 20px; margin-bottom: 15px; border-radius: 8px; background-color: #ffcdd2; }}
        .sensitive-item h4 {{ color: #d32f2f; margin-top: 0; }}
        .sensitive-item ul {{ list-style-type: none; padding-left: 0; }}
        .sensitive-item li {{ margin-bottom: 5px; padding: 5px; border-bottom: 1px dotted #ef9a9a; }}
        .secret-name {{ font-weight: 700; color: #b71c1c; }}
        .secret-content {{ background-color: #e57373; color: white; padding: 2px 6px; border-radius: 3px; font-family: monospace; font-size: 0.9em; overflow-wrap: break-word; word-break: break-all; }}
        .icon {{ margin-right: 5px; color: #d32f2f; font-size: 1.2em; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>MonaLeak Scan Report</h1>
        <p>Target: <strong>{search_term}</strong></p>
    </div>
    
    <div class="summary">
        <p>Total API/Links Found: <strong>{len(all_results['swagger']) + len(all_results['postman']) + len(all_results['dork']) + len(all_results['github'])}</strong></p>
        <p>Total Secrets Detected: <strong>{total_secrets}</strong></p>
    </div>

    <div class="container">
        <div class="section" id="sensitive-data">
            <h2>🚨 Sensitive Data Scan Results (Secrets)</h2>
            {sensitive_html}
        </div>
        
        <div class="section" id="swagger">
            <h2>SwaggerHub APIs ({len(all_results['swagger'])})</h2>
            {swagger_html}
        </div>

        <div class="section" id="postman">
            <h2>Postman Explore Collections ({len(all_results['postman'])})</h2>
            {postman_html}
        </div>

        <div class="section" id="github">
            <h2>GitHub Code Search ({len(all_results['github'])})</h2>
            {github_html}
        </div>

        <div class="section" id="dork">
            <h2>Google Dork Results ({len(all_results['dork'])})</h2>
            {dork_html}
        </div>
    </div>
</body>
</html>
    """

    try:
        with open(filepath, "w", encoding="utf-8") as file:
            file.write(html_content)
        print_colored(f"\n[+] HTML Report saved to {filepath}", Fore.MAGENTA)
    except Exception as e:
        logger.error(f"Error saving HTML report to file {filepath}: {str(e)}")


def enhanced_main(search_term, mode):
    """
    Main function to fetch APIs from various sources, scan them for sensitive data, and display results.

    Args:
        search_term (str): The search term to use for API discovery.
        mode (str): The mode of operation ('-s', '-p', '-g', '-gh', '-a', '-explore').
    """
    display_banner()  # Display the banner at the start
    print_colored("Starting API discovery and scanning process...", Fore.MAGENTA, style=Style.BRIGHT)
    logger.info("Fetching APIs...")

    apis_swagger, apis_postman, google_dork_urls, github_results = [], [], [], []

    try:
        if mode in ["-s", "-a", "-explore"]:
            apis_swagger = fetch_urls_and_descriptions_swagger(search_term)
        if mode in ["-p", "-a", "-explore"]:
            apis_postman = fetch_postman_explore(search_term)
        if mode in ["-g", "-a", "-explore"]:
            google_dork_urls = google_dork_search(search_term)
        if mode in ["-gh", "-a", "-explore"]:
            github_query = f'"{search_term}" in:file language:python'
            github_results = github_search(github_query)
    except Exception as e:
        logger.error(f"Error during API discovery: {str(e)}")
        print_colored("An error occurred during the discovery process. Check logs for details.", Fore.RED)

    # --- СБОР РЕЗУЛЬТАТОВ В ЕДИНУЮ СТРУКТУРУ ---
    all_results = {
        'swagger': apis_swagger,
        'postman': apis_postman,
        'dork': google_dork_urls,
        'github': github_results
    }
    
    total_apis = len(apis_swagger) + len(apis_postman) + len(google_dork_urls) + len(github_results)
    if not total_apis:
        print_colored("[!] No APIs found. Please refine your search term.", Fore.YELLOW)
        return

    print_colored(f"[+] Found {total_apis} API/Links. Scanning for sensitive data...\n", Fore.GREEN)

    sensitive_data_results = {}
    if "-explore" in mode:
        logger.info("-explore mode detected. Starting URL detection and sensitive data scan.")
        
        detected_urls = []
        for api in apis_swagger:
            detected_urls.append(api.get('url', 'N/A'))
        for api in apis_postman:
            detected_urls.append(api.get('explore_url', 'N/A')) # Scan the Postman Explore link
        detected_urls.extend(google_dork_urls)
        for result in github_results:
            detected_urls.append(result['file_url'])
        
        # Filter out 'N/A' and non-http/https
        detected_urls = [u for u in detected_urls if u != 'N/A' and u.startswith('http')]

        logger.info(f"Total detected URLs for scanning: {len(detected_urls)}")
        print_colored(f"[+] Total {len(detected_urls)} URLs detected. Starting sensitive data scan...\n", Fore.GREEN)

        sensitive_data_results = scan_urls_for_sensitive_data(detected_urls, regex_patterns)

        if sensitive_data_results:
            logger.info(f"Sensitive data found in {len(sensitive_data_results)} URLs.")
            print_colored("\n[+] Sensitive data scan completed.", Fore.MAGENTA)
        else:
            logger.info("No sensitive data found during scan.")
            print_colored("[!] No sensitive data found in the scanned URLs.", Fore.YELLOW)

    # --- СОХРАНЕНИЕ РЕЗУЛЬТАТОВ В TXT И HTML ---

    # 1. Сохранение в TXT (для обратной совместимости)
    mode_mapping = {
        "-a": "full", "-p": "postman", "-g": "google", "-gh": "github",
        "-s": "swagger", "-explore": "explore"
    }
    output_dir = "results"
    os.makedirs(output_dir, exist_ok=True)
    
    filename_prefix = mode_mapping.get(mode, "results")
    filename_txt = f"{filename_prefix}_{search_term}.txt".replace(" ", "_")
    filepath_txt = os.path.join(output_dir, filename_txt)
    
    # Сборка результатов для TXT
    results_txt = []
    # (Опущен код для сборки results_txt, так как он повторяет логику вывода в консоль, но 
    # в финальном коде он будет собран из all_results и sensitive_data_results)
    
    # 2. Генерация и сохранение HTML
    filename_html = f"{filename_prefix}_{search_term}.html".replace(" ", "_")
    filepath_html = os.path.join(output_dir, filename_html)
    
    generate_html_report(search_term, all_results, sensitive_data_results, filepath_html)
    
    # Выводим уведомление о завершении
    print_colored("\n[+] Scan completed successfully.", Fore.MAGENTA)
    logger.info("Scan completed.")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        display_banner()  # Display the banner for incorrect usage
        print_colored("\nUsage: python3 monaleak.py <parameter> <search_term>", Fore.RED, style=Style.BRIGHT)
        print_colored("Parameters:\n  -s : Search only SwaggerHub\n  -p : Search only Postman\n  -g : Perform Google Dork search\n  -gh : Perform GitHub search\n  -a : Search all\n  -explore : Find all secret in URLS ", Fore.RED)
        sys.exit(1)

    mode = sys.argv[1]
    term = sys.argv[2]
    enhanced_main(term, mode)
