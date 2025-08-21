from customtkinter import *
from pages.index_request import IndexRequestPage
from pages.config import ConfigPage
from datetime import datetime
from PIL import Image  # Import PIL for image handling

# Optional: Expiry logic (you can remove if not needed)
target_date = datetime(2024, 12, 13)
current_date = datetime.now()

set_appearance_mode("Light")  # Modes: "System" (default), "Dark", "Light"
set_default_color_theme("blue")  # Themes: "blue" (default), "green", "dark-blue"


class DashboardApp(CTk):
    def __init__(self):
        super().__init__()

        self.title("Indexing App Dashboard")
        self.geometry("950x700")

        # Start directly with the dashboard
        self.show_dashboard()

    def show_dashboard(self):
        """Displays the main dashboard."""
        # Configure grid layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Create Left Side Menu
        self.menu_frame = CTkFrame(self, width=200, fg_color="#2B2B2B", corner_radius=0)
        self.menu_frame.grid(row=0, column=0, sticky="nswe")

        self.current_button = None
        self.menu_buttons = {}

        self.create_menu_buttons()

        # Create Main Content Frame
        self.content_frame = CTkFrame(self, corner_radius=10)
        self.content_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nswe")

        # Pages Dictionary
        self.pages = {
            "Config": ConfigPage(self.content_frame),
            "Indexing": IndexRequestPage(self.content_frame),
        }

        # Show default page
        self.show_page("Config")  # Default to Config page

    def create_menu_buttons(self):
        """Creates buttons for the menu with icons."""
        # Load icons
        config_icon_image = Image.open("icons/home.png")
        config_icon = CTkImage(config_icon_image, size=(20, 20))
        indexing_icon_image = Image.open("icons/settings.png")
        indexing_icon = CTkImage(indexing_icon_image, size=(20, 20))
        exit_icon_image = Image.open("icons/logout.png")
        exit_icon = CTkImage(exit_icon_image, size=(20, 20))

        # Config Button (was "Home")
        config_button = CTkButton(
            self.menu_frame,
            text="Config",
            command=lambda: self.on_button_click("Config", "Config"),
            fg_color="black",
            hover_color="black",
            image=config_icon,
            compound="left",
            anchor="w"
        )
        config_button.grid(row=0, column=0, pady=(20, 5), padx=10, sticky="ew")
        self.menu_buttons["Config"] = config_button

        # Indexing Button
        indexing_button = CTkButton(
            self.menu_frame,
            text="Indexing",
            command=lambda: self.on_button_click("Indexing", "Indexing"),
            fg_color="#2B2B2B",
            hover_color="black",
            image=indexing_icon,
            compound="left",
            anchor="w"
        )
        indexing_button.grid(row=1, column=0, pady=(5, 5), padx=10, sticky="ew")
        self.menu_buttons["Indexing"] = indexing_button

        # Exit Button (replaces Logout)
        exit_button = CTkButton(
            self.menu_frame,
            text="Exit",
            command=self.exit_app,
            fg_color="#2B2B2B",
            hover_color="darkred",
            image=exit_icon,
            compound="left",
            anchor="w"
        )
        exit_button.grid(row=2, column=0, pady=(10, 20), padx=10, sticky="ew")
        self.menu_buttons["Exit"] = exit_button

        # Push exit button to bottom
        self.menu_frame.grid_rowconfigure(3, weight=1)
        exit_button.grid(row=3, column=0, pady=(10, 20), padx=10, sticky="sew")

    def on_button_click(self, page_name, button_label):
        """Handles button click events."""
        self.show_page(page_name)

        # Reset all button colors
        for btn_label, btn in self.menu_buttons.items():
            btn.configure(fg_color="#2B2B2B")

        # Highlight the selected button
        selected_button = self.menu_buttons.get(button_label)
        if selected_button:
            selected_button.configure(fg_color="black")
            self.current_button = selected_button

    def show_page(self, page_name):
        """Displays the selected page in the content frame."""
        for widget in self.content_frame.winfo_children():
            widget.pack_forget()

        page = self.pages.get(page_name)
        if page:
            page.pack(fill="both", expand=True)

    def exit_app(self):
        """Closes the application."""
        self.quit()  # or self.destroy()
        self.quit()


if __name__ == "__main__":
    app = DashboardApp()
    app.mainloop()