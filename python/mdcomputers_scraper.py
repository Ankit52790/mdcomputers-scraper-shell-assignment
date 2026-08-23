#!/usr/bin/env python3

"""
MDComputers Product Scraper

Usage:
    python python/mdcomputers_scraper.py "external hard drive"

The script searches MDComputers and extracts:
    - Product name
    - Price
    - Product URL
    - Image URL (when available)
"""

import argparse
import json
import sys
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://mdcomputers.in/"
SEARCH_URL = "https://mdcomputers.in/?route=product/search&search={}"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/151.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_page(search_term: str) -> str:
    """
    Download the MDComputers search results page.
    """

    encoded_term = quote(search_term)
    url = SEARCH_URL.format(encoded_term)

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20,
        )

        response.raise_for_status()

        return response.text

    except requests.exceptions.Timeout:
        raise RuntimeError("Request timed out while contacting MDComputers.")

    except requests.exceptions.HTTPError as exc:
        raise RuntimeError(
            f"MDComputers returned an HTTP error: {exc}"
        )

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Could not connect to MDComputers: {exc}"
        )


def clean_text(value: str) -> str:
    """
    Normalize whitespace.
    """

    return " ".join(value.split())


def extract_price(product_card) -> str:
    """
    Extract the current/sale price from a product card.
    """

    price_selectors = [
        ".price-new",
        ".price",
        ".product-price",
    ]

    for selector in price_selectors:
        price_element = product_card.select_one(selector)

        if price_element:
            price = clean_text(price_element.get_text(" ", strip=True))

            if price:
                return price

    # Fallback: search for an element containing ₹.
    for element in product_card.find_all():
        text = clean_text(element.get_text(" ", strip=True))

        if "₹" in text:
            return text

    return "N/A"


def extract_products(html: str) -> list:
    """
    Parse HTML and return product information.
    """

    soup = BeautifulSoup(html, "html.parser")

    products = []
    seen_urls = set()

    # MDComputers uses product-related containers/classes.
    possible_cards = soup.select(
        ".product-thumb, "
        ".product-layout, "
        ".product-grid, "
        ".product-list"
    )

    for card in possible_cards:

        # Find product link.
        link = card.select_one(
            "a[href*='product'], "
            "h4 a, "
            ".caption h4 a, "
            ".name a"
        )

        if not link:
            continue

        product_name = clean_text(
            link.get_text(" ", strip=True)
        )

        product_url = link.get("href")

        if not product_name or not product_url:
            continue

        product_url = urljoin(BASE_URL, product_url)

        if product_url in seen_urls:
            continue

        # Find image.
        image_url = None

        image = card.select_one("img")

        if image:
            image_url = (
                image.get("data-src")
                or image.get("data-original")
                or image.get("src")
            )

            if image_url:
                image_url = urljoin(BASE_URL, image_url)

        price = extract_price(card)

        products.append(
            {
                "name": product_name,
                "price": price,
                "url": product_url,
                "image_url": image_url,
            }
        )

        seen_urls.add(product_url)

    return products


def fallback_extract_products(html: str) -> list:
    """
    Fallback parser for slightly different page structures.

    This searches product links and then walks upward through
    their parent elements looking for price/image information.
    """

    soup = BeautifulSoup(html, "html.parser")

    products = []
    seen_urls = set()

    product_links = soup.select(
        "a[href*='product'], "
        "a[href*='product_id']"
    )

    for link in product_links:

        name = clean_text(link.get_text(" ", strip=True))

        href = link.get("href")

        if not name or not href:
            continue

        # Ignore navigation links.
        if len(name) < 3:
            continue

        product_url = urljoin(BASE_URL, href)

        if product_url in seen_urls:
            continue

        # Walk up a few levels looking for product information.
        parent = link

        for _ in range(5):

            if parent.parent:
                parent = parent.parent

            text = clean_text(
                parent.get_text(" ", strip=True)
            )

            if "₹" in text:
                price = extract_price(parent)

                image_url = None

                image = parent.select_one("img")

                if image:
                    image_url = (
                        image.get("data-src")
                        or image.get("data-original")
                        or image.get("src")
                    )

                    if image_url:
                        image_url = urljoin(
                            BASE_URL,
                            image_url
                        )

                products.append(
                    {
                        "name": name,
                        "price": price,
                        "url": product_url,
                        "image_url": image_url,
                    }
                )

                seen_urls.add(product_url)

                break

    return products


def main():
    parser = argparse.ArgumentParser(
        description="Scrape products from MDComputers."
    )

    parser.add_argument(
        "search_term",
        help='Search term, e.g. "external hard drive"',
    )

    args = parser.parse_args()

    search_term = args.search_term.strip()

    if not search_term:
        print(
            "Error: search term cannot be empty.",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        html = fetch_page(search_term)

        products = extract_products(html)

        # Use fallback parser if the main parser finds nothing.
        if not products:
            products = fallback_extract_products(html)

        if not products:
            print(
                f'No products found for "{search_term}".',
                file=sys.stderr,
            )
            sys.exit(0)

        # Print JSON output.
        print(
            json.dumps(
                products,
                indent=2,
                ensure_ascii=False,
            )
        )

    except RuntimeError as exc:
        print(
            f"Error: {exc}",
            file=sys.stderr,
        )
        sys.exit(1)

    except KeyboardInterrupt:
        print(
            "\nScraping interrupted.",
            file=sys.stderr,
        )
        sys.exit(130)


if __name__ == "__main__":
    main()