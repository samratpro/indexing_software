from customtkinter import *
from models import Session, Website, IndexingRequest, DailyQuota
import threading
import requests
from xml.etree import ElementTree as ET
from datetime import datetime, date
from google.oauth2 import service_account
from googleapiclient.discovery import build
import json
import os
from urllib.parse import urlparse
import time


class IndexRequestPage(CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)

        self.session = Session()
        self.indexing_active = False
        self.stop_event = threading.Event()

        # Main label
        self.label = CTkLabel(self, text="Index Request Manager", height=30, width=200, font=("Arial", 20))
        self.label.grid(row=0, column=0, columnspan=2, pady=10)

        # Main scroll frame
        self.scrollable_frame = CTkScrollableFrame(self, width=700, height=500, border_width=1)
        self.scrollable_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=10)

        # Configure row and column weights for resizing
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Website Selection Frame
        self.selection_frame = CTkFrame(self.scrollable_frame)
        self.selection_frame.grid(row=0, column=0, pady=10, padx=20, sticky="ew")

        self.website_label = CTkLabel(self.selection_frame, text="Select Website:", anchor='w', width=120)
        self.website_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        # Get websites for dropdown
        self.websites = self.session.query(Website).all()
        website_names = [website.name for website in self.websites]
        self.selected_website = StringVar(value=website_names[0] if website_names else "")

        self.website_dropdown = CTkOptionMenu(self.selection_frame, variable=self.selected_website,
                                              values=website_names, width=300, command=self.on_website_selected)
        self.website_dropdown.grid(row=0, column=1, padx=10, pady=10, sticky="w")

        # Refresh websites button
        self.refresh_websites_btn = CTkButton(self.selection_frame, text="Refresh Websites", width=120,
                                              command=self.refresh_websites_list)
        self.refresh_websites_btn.grid(row=0, column=2, padx=10, pady=10, sticky="w")

        # Stats Frame
        self.stats_frame = CTkFrame(self.scrollable_frame)
        self.stats_frame.grid(row=1, column=0, pady=10, padx=20, sticky="ew")

        self.total_pages_label = CTkLabel(self.stats_frame, text="Total Pages in Sitemap: 0", anchor='w')
        self.total_pages_label.grid(row=0, column=0, padx=10, pady=5, sticky="w")

        self.indexed_pages_label = CTkLabel(self.stats_frame, text="Already Indexed: 0", anchor='w')
        self.indexed_pages_label.grid(row=0, column=1, padx=10, pady=5, sticky="w")

        self.today_quota_label = CTkLabel(self.stats_frame, text="Today's Requests: 0/200", anchor='w')
        self.today_quota_label.grid(row=1, column=0, padx=10, pady=5, sticky="w")

        self.to_index_label = CTkLabel(self.stats_frame, text="Pages to Index: 0", anchor='w')
        self.to_index_label.grid(row=1, column=1, padx=10, pady=5, sticky="w")

        # Control Buttons Frame
        self.control_frame = CTkFrame(self.scrollable_frame)
        self.control_frame.grid(row=2, column=0, pady=10, padx=20, sticky="ew")

        self.parse_btn = CTkButton(self.control_frame, text="Parse Sitemap", width=150,
                                   command=self.parse_sitemap_thread)
        self.parse_btn.grid(row=0, column=0, padx=10, pady=10)

        self.start_btn = CTkButton(self.control_frame, text="Start Indexing", width=150,
                                   fg_color=('#006262'), command=self.start_indexing_thread)
        self.start_btn.grid(row=0, column=1, padx=10, pady=10)

        self.stop_btn = CTkButton(self.control_frame, text="Stop Indexing", width=150,
                                  fg_color=('#D03535'), command=self.stop_indexing,
                                  state="disabled")
        self.stop_btn.grid(row=0, column=2, padx=10, pady=10)

        # Log Frame
        self.log_frame = CTkFrame(self.scrollable_frame)
        self.log_frame.grid(row=3, column=0, pady=10, padx=20, sticky="nsew")

        self.log = CTkTextbox(self.log_frame, width=650, height=300,
                              fg_color=('black', 'white'), text_color=('white', 'black'))
        self.log.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")

        # Configure weights for responsive layout
        self.scrollable_frame.columnconfigure(0, weight=1)
        self.log_frame.columnconfigure(0, weight=1)
        self.log_frame.rowconfigure(0, weight=1)

        # Initialize stats if a website is selected
        if website_names:
            self.update_stats()

    def refresh_websites_list(self):
        """Refresh the websites dropdown list"""
        self.session = Session()  # Refresh session
        self.websites = self.session.query(Website).all()
        website_names = [website.name for website in self.websites]

        # Update dropdown values
        self.website_dropdown.configure(values=website_names)

        if website_names:
            # Keep current selection if it still exists, otherwise select first
            current_selection = self.selected_website.get()
            if current_selection not in website_names:
                self.selected_website.set(website_names[0])
        else:
            self.selected_website.set("")

        self.log_message("Websites list refreshed")

    def on_website_selected(self, choice):
        """Handle website selection change"""
        self.update_stats()

    def get_selected_website(self):
        website_name = self.selected_website.get()
        if not website_name:
            return None
        return self.session.query(Website).filter_by(name=website_name).first()

    def update_stats(self):
        website = self.get_selected_website()
        if not website:
            return

        # Get total pages from sitemap (this would be updated after parsing)
        total_pages = self.session.query(IndexingRequest).filter_by(website_id=website.id).count()

        # Get indexed pages
        indexed_pages = self.session.query(IndexingRequest).filter_by(
            website_id=website.id, is_indexed=True).count()

        # Get today's quota usage
        today = date.today()
        daily_quota = self.session.query(DailyQuota).filter_by(
            website_id=website.id, date=today).first()

        today_requests = daily_quota.requests_made if daily_quota else 0

        # Update labels
        self.total_pages_label.configure(text=f"Total Pages in Sitemap: {total_pages}")
        self.indexed_pages_label.configure(text=f"Already Indexed: {indexed_pages}")
        self.today_quota_label.configure(text=f"Today's Requests: {today_requests}/200")
        self.to_index_label.configure(text=f"Pages to Index: {total_pages - indexed_pages}")

    def log_message(self, message):
        self.log.insert(END, f"{datetime.now().strftime('%H:%M:%S')} - {message}\n")
        self.log.see(END)

    def parse_sitemap_thread(self):
        thread = threading.Thread(target=self.parse_sitemap)
        thread.daemon = True
        thread.start()




















    def parse_sitemap(self):
        website = self.get_selected_website()
        if not website:
            self.log_message("No website selected!")
            return

        self.log_message(f"Parsing sitemap for {website.name}...")
        self.log_message(f"Sitemap URL: {website.sitemap_url}")
        self.parse_btn.configure(state="disabled")

        try:
            # Fetch sitemap
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            self.log_message("Sending request to sitemap URL...")
            response = requests.get(website.sitemap_url, timeout=30, headers=headers)
            self.log_message(f"Response status: {response.status_code}")

            if response.status_code != 200:
                self.log_message(f"Failed to fetch sitemap: HTTP {response.status_code}")
                self.parse_btn.configure(state="normal")
                return

            # Parse with depth control (start with depth 0)
            urls = self.parse_sitemap_with_depth(response.content, website.sitemap_url, depth=0, max_depth=3)

            self.log_message(f"Total URLs found: {len(urls)}")

            if not urls:
                self.log_message("No URLs found in sitemap!")
                self.parse_btn.configure(state="normal")
                return

            self.log_message(f"Found {len(urls)} URLs across all sitemaps")

            # Check which URLs are already indexed
            existing_urls = {req.url for req in
                             self.session.query(IndexingRequest.url)
                             .filter_by(website_id=website.id)
                             .all()}

            new_urls = [url for url in urls if url not in existing_urls]

            if not new_urls:
                self.log_message("No new URLs to add - all URLs already in database")
                self.parse_btn.configure(state="normal")
                return

            # Add new URLs to database
            for url in new_urls:
                indexing_request = IndexingRequest(website_id=website.id, url=url)
                self.session.add(indexing_request)

            self.session.commit()
            self.log_message(f"Added {len(new_urls)} new URLs to indexing queue")

            # Update stats
            self.update_stats()

        except Exception as e:
            self.log_message(f"Error parsing sitemap: {str(e)}")
            import traceback
            self.log_message(f"Traceback: {traceback.format_exc()}")

        self.parse_btn.configure(state="normal")

    def parse_sitemap_with_depth(self, content, sitemap_url, depth=0, max_depth=3):
        """Parse sitemap with depth control to prevent infinite recursion"""
        urls = []

        if depth > max_depth:
            self.log_message(f"Max depth reached ({max_depth}), stopping recursion")
            return urls

        self.log_message(f"Parsing sitemap at depth {depth}: {sitemap_url}")

        try:
            # Remove namespaces for easier parsing
            content_str = content.decode('utf-8', errors='ignore')
            content_str = content_str.replace('xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"', '')
            content_str = content_str.replace('xmlns="http://www.google.com/schemas/sitemap/0.84"', '')
            content = content_str.encode('utf-8')

            # Parse XML
            try:
                root = ET.fromstring(content)
                self.log_message(f"Root tag: {root.tag}")
            except ET.ParseError as e:
                self.log_message(f"XML ParseError: {str(e)}")
                return urls

            # Check if this is a sitemap index or URL set
            root_tag_lower = root.tag.lower()
            is_sitemap_index = ('sitemapindex' in root_tag_lower)
            is_urlset = ('urlset' in root_tag_lower)

            # If we can't determine by root tag, check child elements
            if not is_sitemap_index and not is_urlset:
                for elem in root:
                    elem_tag = elem.tag.lower()
                    if 'sitemap' in elem_tag:
                        is_sitemap_index = True
                        break
                    elif 'url' in elem_tag:
                        is_urlset = True
                        break

            self.log_message(f"Is sitemap index: {is_sitemap_index}, Is URL set: {is_urlset}")

            if is_sitemap_index:
                # Parse sitemap index (list of other sitemaps)
                self.log_message("Found sitemap index, parsing sub-sitemaps...")
                urls = self.parse_sitemap_index_with_depth(root, sitemap_url, depth, max_depth)
            elif is_urlset:
                # Parse URL set (actual content URLs)
                self.log_message("Found URL set, parsing URLs...")
                urls = self.parse_urlset(root, sitemap_url, depth, max_depth)
            else:
                self.log_message("Unknown sitemap format, trying to parse as URL set...")
                urls = self.parse_urlset(root, sitemap_url, depth, max_depth)

        except Exception as e:
            self.log_message(f"Error parsing sitemap {sitemap_url}: {str(e)}")

        return urls

    def parse_sitemap_index_with_depth(self, root, base_url, depth, max_depth):
        """Parse a sitemap index with depth control"""
        urls = []

        # Find all sitemap elements
        sitemap_elements = root.findall('.//sitemap') or root.findall('sitemap')
        self.log_message(f"Found {len(sitemap_elements)} sitemap elements")

        for sitemap_elem in sitemap_elements:
            # Get the loc (URL) of the sub-sitemap
            loc_elem = sitemap_elem.find('loc')
            if loc_elem is not None and loc_elem.text:
                sub_sitemap_url = loc_elem.text.strip()
                self.log_message(f"Found sub-sitemap: {sub_sitemap_url}")

                # Check if we should parse this sub-sitemap based on URL pattern
                if not self.should_parse_sitemap(sub_sitemap_url, depth):
                    self.log_message(f"Skipping sub-sitemap (doesn't match pattern): {sub_sitemap_url}")
                    continue

                try:
                    # Fetch the sub-sitemap
                    headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                    response = requests.get(sub_sitemap_url, timeout=30, headers=headers)
                    if response.status_code == 200:
                        # Recursively parse the sub-sitemap with increased depth
                        sub_urls = self.parse_sitemap_with_depth(response.content, sub_sitemap_url, depth + 1,
                                                                 max_depth)
                        urls.extend(sub_urls)
                        self.log_message(f"Found {len(sub_urls)} URLs in {sub_sitemap_url}")
                    else:
                        self.log_message(f"Failed to fetch sub-sitemap: HTTP {response.status_code}")
                except Exception as e:
                    self.log_message(f"Error parsing sub-sitemap {sub_sitemap_url}: {str(e)}")

        return urls

    def parse_urlset(self, root, sitemap_url, depth, max_depth):
        """Parse a URL set (sitemap with actual content URLs)"""
        urls = []

        # Find all URL elements
        url_elements = root.findall('.//url') or root.findall('url')
        self.log_message(f"Found {len(url_elements)} URL elements")

        for url_elem in url_elements:
            loc_elem = url_elem.find('loc')
            if loc_elem is not None and loc_elem.text:
                url = loc_elem.text.strip()

                # Check if this is a content URL or another sitemap
                if self.is_content_url(url):
                    # It's a content URL, add to results
                    if url.startswith('http://') or url.startswith('https://'):
                        urls.append(url)
                        if len(urls) <= 3:  # Log first few URLs for debugging
                            self.log_message(f"Found content URL: {url}")
                else:
                    # It might be another sitemap, check if we should follow it
                    self.log_message(f"Found potential nested sitemap: {url}")

                    if depth < max_depth and self.should_parse_sitemap(url, depth):
                        try:
                            # Fetch the nested sitemap
                            headers = {
                                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                            }
                            response = requests.get(url, timeout=30, headers=headers)
                            if response.status_code == 200:
                                # Recursively parse the nested sitemap
                                nested_urls = self.parse_sitemap_with_depth(response.content, url, depth + 1, max_depth)
                                urls.extend(nested_urls)
                                self.log_message(f"Found {len(nested_urls)} URLs in nested sitemap: {url}")
                            else:
                                self.log_message(f"Failed to fetch nested sitemap: HTTP {response.status_code}")
                        except Exception as e:
                            self.log_message(f"Error parsing nested sitemap {url}: {str(e)}")
                    else:
                        self.log_message(f"Not parsing nested sitemap (depth limit or pattern): {url}")

        return urls

    def is_content_url(self, url):
        """Check if a URL is a content URL (not a sitemap)"""
        # Common content URL extensions
        content_extensions = ['.html', '.htm', '.php', '.aspx', '.jsp', '.xml', '.pdf',
                              '.doc', '.docx', '.txt', '.rtf', '.csv', '.xls', '.xlsx']

        # Common sitemap indicators
        sitemap_indicators = ['sitemap', 'sitemap_index', 'sitemap.xml', 'sitemap.txt']

        # Check if URL has a content extension
        has_content_extension = any(url.lower().endswith(ext) for ext in content_extensions)

        # Check if URL looks like a sitemap
        is_sitemap = any(indicator in url.lower() for indicator in sitemap_indicators)

        # Check if URL has query parameters (often indicates dynamic content)
        has_query_params = '?' in url and '=' in url

        # URL is content if it has a content extension, OR has query parameters, OR doesn't look like a sitemap
        return has_content_extension or has_query_params or not is_sitemap

    def should_parse_sitemap(self, sitemap_url, current_depth):
        """Determine if we should parse a sitemap based on URL pattern and depth"""
        # Don't parse if we're already at max depth
        if current_depth >= 3:  # Max depth is 3
            return False

        # Common sitemap patterns to follow
        sitemap_patterns = [
            'sitemap', 'post-sitemap', 'page-sitemap', 'category-sitemap',
            'tag-sitemap', 'product-sitemap', 'image-sitemap', 'video-sitemap'
        ]

        # Check if URL matches any sitemap pattern
        sitemap_url_lower = sitemap_url.lower()
        matches_pattern = any(pattern in sitemap_url_lower for pattern in sitemap_patterns)

        # Also check if it ends with .xml (common sitemap extension)
        is_xml = sitemap_url_lower.endswith('.xml')

        # Parse if it matches patterns or is XML, but not if it's too deep
        return matches_pattern or is_xml















    def start_indexing_thread(self):
        thread = threading.Thread(target=self.start_indexing)
        thread.daemon = True
        thread.start()

    def start_indexing(self):
        website = self.get_selected_website()
        if not website:
            self.log_message("No website selected!")
            return

        # Check if we have a service account file
        if not os.path.exists(website.service_account_json):
            self.log_message("Service account JSON file not found!")
            return

        # Check today's quota
        today = date.today()
        daily_quota = self.session.query(DailyQuota).filter_by(
            website_id=website.id, date=today).first()

        if not daily_quota:
            daily_quota = DailyQuota(website_id=website.id, date=today, requests_made=0)
            self.session.add(daily_quota)
            self.session.commit()

        if daily_quota.requests_made >= 200:
            self.log_message("Daily quota (200 requests) already reached. Try again tomorrow.")
            return

        # Get URLs that need indexing
        urls_to_index = self.session.query(IndexingRequest).filter_by(
            website_id=website.id, is_indexed=False).all()

        if not urls_to_index:
            self.log_message("No URLs need indexing!")
            return

        self.log_message(f"Starting indexing for {len(urls_to_index)} URLs...")

        # Update UI
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.indexing_active = True
        self.stop_event.clear()

        # Authenticate with Google
        try:
            credentials = service_account.Credentials.from_service_account_file(
                website.service_account_json,
                scopes=['https://www.googleapis.com/auth/indexing']
            )

            indexing_service = build('indexing', 'v3', credentials=credentials)

            # Process URLs
            successful = 0
            failed = 0

            for i, indexing_request in enumerate(urls_to_index):
                if self.stop_event.is_set():
                    self.log_message("Indexing stopped by user")
                    break

                # Check daily quota
                if daily_quota.requests_made >= 200:
                    self.log_message("Daily quota reached. Stopping indexing.")
                    break

                try:
                    # Submit URL to Google Indexing API
                    response = indexing_service.urlNotifications().publish(
                        body={
                            'url': indexing_request.url,
                            'type': 'URL_UPDATED'
                        }
                    ).execute()

                    # Update database
                    indexing_request.is_indexed = True
                    indexing_request.google_request_id = response.get('urlNotificationMetadata', {}).get('latestUpdate',
                                                                                                         {}).get('url')

                    # Update daily quota
                    daily_quota.requests_made += 1

                    successful += 1
                    self.log_message(f"Indexed: {indexing_request.url}")

                except Exception as e:
                    failed += 1
                    self.log_message(f"Failed to index {indexing_request.url}: {str(e)}")

                # Update stats every 10 URLs
                if i % 10 == 0:
                    self.session.commit()
                    self.update_stats()

                # Small delay to avoid rate limiting
                time.sleep(1)

            # Final commit
            self.session.commit()
            self.update_stats()
            self.log_message(f"Indexing completed. Successful: {successful}, Failed: {failed}")

        except Exception as e:
            self.log_message(f"Authentication error: {str(e)}")

        # Reset UI
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.indexing_active = False

    def stop_indexing(self):
        self.stop_event.set()
        self.log_message("Stopping indexing...")
        self.stop_btn.configure(state="disabled")