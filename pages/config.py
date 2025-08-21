from customtkinter import *
import webbrowser, os
from tkinter import END, filedialog
from models import Website, Session
from sqlalchemy.exc import SQLAlchemyError
import shutil


class ConfigPage(CTkFrame):
    def __init__(self, parent, on_websites_changed=None):
        super().__init__(parent)
        self.on_websites_changed = on_websites_changed  # Callback function

        self.base_path = os.path.join(os.getcwd(), "appdata")
        if not os.path.exists(self.base_path):
            os.makedirs(self.base_path)

        self.service_accounts_path = os.path.join(self.base_path, "service_accounts")
        if not os.path.exists(self.service_accounts_path):
            os.makedirs(self.service_accounts_path)

        # Main label
        self.label = CTkLabel(self, text="Indexer Configuration", height=30, width=200, font=("Arial", 20))
        self.label.grid(row=0, column=0, columnspan=2, pady=10)

        # Main scroll frame
        self.scrollable_frame = CTkScrollableFrame(self, width=700, height=500, border_width=1)
        self.scrollable_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=10)

        # Configure row and column weights for resizing
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Configuration Form Frame
        self.config_frame = CTkFrame(self.scrollable_frame, fg_color=('#F0F0F0'))
        self.config_frame.grid(row=0, column=0, pady=10, padx=20, sticky="ew")

        # Website Name
        self.name_label = CTkLabel(self.config_frame, text="Website Name:", anchor='w', width=120)
        self.name_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.name_entry = CTkEntry(self.config_frame, width=300)
        self.name_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        # Website URL
        self.url_label = CTkLabel(self.config_frame, text="Website URL:", anchor='w', width=120)
        self.url_label.grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.url_entry = CTkEntry(self.config_frame, width=300)
        self.url_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")

        # Sitemap URL
        self.sitemap_label = CTkLabel(self.config_frame, text="Sitemap URL:", anchor='w', width=120)
        self.sitemap_label.grid(row=2, column=0, padx=10, pady=10, sticky="w")
        self.sitemap_entry = CTkEntry(self.config_frame, width=300)
        self.sitemap_entry.grid(row=2, column=1, padx=10, pady=10, sticky="ew")

        # Service Account JSON File
        self.json_path = None
        self.json_label = CTkLabel(self.config_frame, text="Service Account JSON:", anchor='w', width=120)
        self.json_label.grid(row=3, column=0, padx=10, pady=10, sticky="w")

        self.json_button = CTkButton(self.config_frame, text="Select JSON File", width=120,
                                     command=self.select_json_file)
        self.json_button.grid(row=3, column=1, padx=10, pady=10, sticky="w")

        self.json_file_label = CTkLabel(self.config_frame, text="No file selected",
                                        anchor='w', width=300, wraplength=300)
        self.json_file_label.grid(row=4, column=1, padx=10, pady=(0, 10), sticky="w")

        # Save Button
        self.save_button = CTkButton(self.config_frame, text="Save Configuration",
                                     fg_color=('#006262'), command=self.save_configuration)
        self.save_button.grid(row=5, column=0, columnspan=2, padx=10, pady=10)

        # Websites List Frame
        self.websites_frame = CTkFrame(self.scrollable_frame)
        self.websites_frame.grid(row=1, column=0, pady=10, padx=20, sticky="ew")

        self.websites_label = CTkLabel(self.websites_frame, text="Configured Websites:",
                                       font=("Arial", 16))
        self.websites_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        # Refresh button
        self.refresh_button = CTkButton(self.websites_frame, text="Refresh List",
                                        width=100, command=self.load_websites)
        self.refresh_button.grid(row=0, column=1, padx=10, pady=10, sticky="e")

        # Websites list container
        self.websites_container = CTkFrame(self.websites_frame)
        self.websites_container.grid(row=1, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")

        # Load existing websites
        self.load_websites()

        # Copyright section
        self.copyright = CTkLabel(self.scrollable_frame, text="Need any help?", width=700)
        self.copyright.grid(row=3, column=0, padx=5, pady=(20, 5))
        self.copy_button = CTkButton(self.scrollable_frame, text="Contact With Developer",
                                     fg_color=('#2374E1'),
                                     command=lambda: webbrowser.open_new('https://www.facebook.com/samratprodev/'))
        self.copy_button.grid(row=4, column=0, padx=5, pady=(5, 20))

        # Configure column weights for responsive layout
        self.config_frame.columnconfigure(1, weight=1)
        self.websites_frame.columnconfigure(0, weight=1)
        self.websites_frame.columnconfigure(1, weight=0)

    def select_json_file(self):
        file_path = filedialog.askopenfilename(
            title="Select Google Service Account JSON File",
            filetypes=[("JSON Files", "*.json")]
        )
        if file_path:
            self.json_path = file_path
            self.json_file_label.configure(text=os.path.basename(file_path))

    def save_configuration(self):
        name = self.name_entry.get().strip()
        url = self.url_entry.get().strip()
        sitemap_url = self.sitemap_entry.get().strip()

        if not all([name, url, sitemap_url, self.json_path]):
            print("Please fill all fields and select a JSON file")
            return

        try:
            # Copy the JSON file to our service accounts directory
            json_filename = f"{name.replace(' ', '_')}_service_account.json"
            destination_path = os.path.join(self.service_accounts_path, json_filename)
            shutil.copy2(self.json_path, destination_path)

            # Save to database
            session = Session()
            website = Website(
                name=name,
                url=url,
                sitemap_url=sitemap_url,
                service_account_json=destination_path
            )
            session.add(website)
            session.commit()
            session.close()

            print("Configuration saved successfully!")

            # Clear form
            self.name_entry.delete(0, END)
            self.url_entry.delete(0, END)
            self.sitemap_entry.delete(0, END)
            self.json_path = None
            self.json_file_label.configure(text="No file selected")

            # Refresh websites list
            self.load_websites()

            # Notify other pages about the change
            if self.on_websites_changed:
                self.on_websites_changed()

        except Exception as e:
            print(f"Error saving configuration: {e}")

    def load_websites(self):
        # Clear existing widgets
        for widget in self.websites_container.winfo_children():
            widget.destroy()

        try:
            session = Session()
            websites = session.query(Website).all()
            session.close()

            if not websites:
                no_data_label = CTkLabel(self.websites_container, text="No websites configured yet.")
                no_data_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
                return

            # Create header row
            header_name = CTkLabel(self.websites_container, text="Website Name", font=("Arial", 12, "bold"))
            header_name.grid(row=0, column=0, padx=10, pady=5, sticky="w")

            header_url = CTkLabel(self.websites_container, text="URL", font=("Arial", 12, "bold"))
            header_url.grid(row=0, column=1, padx=10, pady=5, sticky="w")

            header_sitemap = CTkLabel(self.websites_container, text="Sitemap", font=("Arial", 12, "bold"))
            header_sitemap.grid(row=0, column=2, padx=10, pady=5, sticky="w")

            header_actions = CTkLabel(self.websites_container, text="Actions", font=("Arial", 12, "bold"))
            header_actions.grid(row=0, column=3, padx=10, pady=5, sticky="w")

            # Add each website as a row
            for i, website in enumerate(websites, 1):
                # Website name
                name_label = CTkLabel(self.websites_container, text=website.name, wraplength=150)
                name_label.grid(row=i, column=0, padx=10, pady=5, sticky="w")

                # Website URL
                url_label = CTkLabel(self.websites_container, text=website.url, wraplength=200)
                url_label.grid(row=i, column=1, padx=10, pady=5, sticky="w")

                # Sitemap URL
                sitemap_label = CTkLabel(self.websites_container, text=website.sitemap_url, wraplength=200)
                sitemap_label.grid(row=i, column=2, padx=10, pady=5, sticky="w")

                # Delete button
                delete_btn = CTkButton(self.websites_container, text="Delete", width=80,
                                       fg_color=("#D03535"), hover_color=("#A02A2A"),
                                       command=lambda w=website: self.delete_website(w))
                delete_btn.grid(row=i, column=3, padx=10, pady=5)

        except SQLAlchemyError as e:
            print(f"Database error: {e}")
            error_label = CTkLabel(self.websites_container, text="Error loading websites from database.")
            error_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")

    def delete_website(self, website):
        try:
            session = Session()

            # Remove the JSON file
            if os.path.exists(website.service_account_json):
                os.remove(website.service_account_json)

            # Delete from database
            session.delete(website)
            session.commit()
            session.close()

            print(f"Website '{website.name}' deleted successfully!")

            # Refresh the list
            self.load_websites()

            # Notify other pages about the change
            if self.on_websites_changed:
                self.on_websites_changed()

        except Exception as e:
            print(f"Error deleting website: {e}")