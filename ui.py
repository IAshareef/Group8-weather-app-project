# ui.py
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from io import BytesIO
import requests
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from weather_client import WeatherClient
import os
import threading
import itertools


FAV_FILE = "favorites.txt"


class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🌤️ API Weather Dashboard")
        self.root.geometry("800x880")
        self.root.configure(bg="#e8f0fe")
        self.client = WeatherClient()
        self.chart_canvas = None

        # ----------------- HEADER -----------------
        header = tk.Label(
            root, text="🌦️ Weather Dashboard",
            font=("Segoe UI", 22, "bold"),
            bg="#1a73e8", fg="white", pady=15
        )
        header.pack(fill="x")

        # ----------------- SEARCH SECTION -----------------
        search_frame = tk.Frame(root, bg="#e8f0fe")
        search_frame.pack(pady=20)

        self.city_entry = tk.Entry(
            search_frame, font=("Segoe UI", 14),
            width=30, relief="flat", bd=2, justify="center"
        )
        self.city_entry.pack(side="left", padx=5, ipady=5)

        search_btn = tk.Button(
            search_frame, text="🔍 Search", font=("Segoe UI", 12, "bold"),
            bg="#1a73e8", fg="white", activebackground="#185abc",
            activeforeground="white", relief="flat", padx=10, pady=5,
            command=self.search_weather
        )
        search_btn.pack(side="left", padx=5)

        save_btn = tk.Button(
            search_frame, text="💾 Save City", font=("Segoe UI", 12, "bold"),
            bg="#34a853", fg="white", activebackground="#0b8043",
            activeforeground="white", relief="flat", padx=10, pady=5,
            command=self.save_city
        )
        save_btn.pack(side="left", padx=5)

        # ----------------- CURRENT WEATHER -----------------
        self.weather_frame = tk.Frame(root, bg="#ffffff", bd=2, relief="groove")
        self.weather_frame.pack(padx=30, pady=15, fill="x")

        self.icon_label = tk.Label(self.weather_frame, bg="#ffffff")
        self.icon_label.pack(pady=10)

        self.info_label = tk.Label(
            self.weather_frame, text="", font=("Segoe UI", 16),
            bg="#ffffff", fg="#202124", justify="center"
        )
        self.info_label.pack()

        # ----------------- FORECAST SECTION -----------------
        forecast_header = tk.Label(
            root, text="📅 5-Day Forecast", font=("Segoe UI", 18, "bold"),
            bg="#e8f0fe", fg="#202124"
        )
        forecast_header.pack(pady=(20, 5))

        self.forecast_label = tk.Label(
            root, text="", font=("Segoe UI", 11),
            bg="#e8f0fe", fg="#202124", justify="center"
        )
        self.forecast_label.pack()

        # ----------------- CHART SECTION -----------------
        self.chart_canvas = None

        # ----------------- FAVOURITE CITIES -----------------
        fav_title = tk.Label(
            root, text="⭐ Favourite Cities", font=("Segoe UI", 18, "bold"),
            bg="#e8f0fe", fg="#202124"
        )
        fav_title.pack(pady=(20, 5))

        self.fav_frame = tk.Frame(root, bg="#e8f0fe")
        self.fav_frame.pack()

        # ----------------- LOADING AREA -----------------
        self.loading_frame = tk.Frame(root, bg="#e8f0fe")
        self.loading_frame.pack(pady=(10, 5))

        self.loading_label = tk.Label(
            self.loading_frame, text="", font=("Segoe UI", 12, "italic"),
            bg="#e8f0fe", fg="#5f6368"
        )
        self.loading_label.pack()

        self.progress = ttk.Progressbar(
            self.loading_frame, orient="horizontal",
            mode="indeterminate", length=250
        )
        self.progress.pack(pady=5)
        self._spinner_running = False

        # Load favourites & auto location
        self.load_favorites()
        self.load_location_weather()

    # ----------------- WEATHER METHODS -----------------
    def search_weather(self, city=None):
        city = city or self.city_entry.get().strip()
        if not city:
            messagebox.showwarning("Input Error", "Please enter a city name.")
            return

        # Start spinner and progress
        self.start_spinner()

        # Run the API call in a background thread
        def worker():
            try:
                weather_data = self.client.fetch_weather(city)
                self.root.after(0, lambda: self.display_weather(weather_data))
            except ConnectionError:
                self.root.after(0, lambda: messagebox.showerror("Error", "Failed to fetch weather data. Check your internet or API key."))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            finally:
                self.root.after(0, self.stop_spinner)

        threading.Thread(target=worker, daemon=True).start()

    def display_weather(self, data):
        current = data["current"]
        forecast = data["forecast"]

        city_name = current["name"]
        temp = current["main"]["temp"]
        desc = current["weather"][0]["description"].title()
        icon_code = current["weather"][0]["icon"]

        # --- Display icon ---
        icon_url = f"http://openweathermap.org/img/wn/{icon_code}@2x.png"
        icon_response = requests.get(icon_url)
        icon_image = Image.open(BytesIO(icon_response.content))
        icon_photo = ImageTk.PhotoImage(icon_image)
        self.icon_label.config(image=icon_photo)
        self.icon_label.image = icon_photo

        self.info_label.config(text=f"{city_name}\n{temp}°C\n{desc}")

        # --- Forecast ---
        forecast_text = ""
        dates, min_temps, max_temps = [], [], []

        for i in range(0, 40, 8):
            day = forecast["list"][i]
            date = datetime.fromtimestamp(day["dt"]).strftime("%a %d %b")
            min_t = day["main"]["temp_min"]
            max_t = day["main"]["temp_max"]
            forecast_text += f"{date}: {min_t:.1f}°C / {max_t:.1f}°C\n"
            dates.append(date)
            min_temps.append(min_t)
            max_temps.append(max_t)

        self.forecast_label.config(text=forecast_text)
        self.show_chart(dates, min_temps, max_temps)

    def show_chart(self, dates, min_temps, max_temps):
        if self.chart_canvas:
            self.chart_canvas.get_tk_widget().destroy()

        fig, ax = plt.subplots(figsize=(6, 3), dpi=100)
        ax.plot(dates, max_temps, marker='o', color="#ea4335", label="Max Temp (°C)")
        ax.plot(dates, min_temps, marker='o', color="#1a73e8", label="Min Temp (°C)")
        ax.set_title("5-Day Temperature Trend", fontsize=12, fontweight="bold")
        ax.set_xlabel("Date")
        ax.set_ylabel("Temperature (°C)")
        ax.legend()
        ax.grid(True, linestyle="--", alpha=0.6)
        fig.tight_layout()

        self.chart_canvas = FigureCanvasTkAgg(fig, master=self.root)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(pady=10)

    # ----------------- FAVOURITES -----------------
    def load_favorites(self):
        for widget in self.fav_frame.winfo_children():
            widget.destroy()

        if not os.path.exists(FAV_FILE):
            open(FAV_FILE, "w").close()

        with open(FAV_FILE, "r") as file:
            cities = [line.strip() for line in file if line.strip()]

        for city in cities:
            btn = tk.Button(
                self.fav_frame, text=city, font=("Segoe UI", 11, "bold"),
                bg="#f1f3f4", fg="#202124", relief="flat", width=20,
                command=lambda c=city: self.search_weather(c)
            )
            btn.pack(pady=3)

    def save_city(self):
        city = self.city_entry.get().strip()
        if not city:
            messagebox.showwarning("Input Error", "Enter a city before saving.")
            return

        with open(FAV_FILE, "a+") as file:
            file.seek(0)
            cities = [line.strip().lower() for line in file.readlines()]
            if city.lower() not in cities:
                file.write(city + "\n")
                messagebox.showinfo("Saved", f"'{city}' added to favourites!")
                self.load_favorites()
            else:
                messagebox.showinfo("Info", f"'{city}' is already in favourites.")

    # ----------------- GEOLOCATION -----------------
    def load_location_weather(self):
        try:
            res = requests.get("https://ipapi.co/json/", timeout=5)
            res.raise_for_status()
            data = res.json()
            city = data.get("city")
            if city:
                self.city_entry.delete(0, tk.END)
                self.city_entry.insert(0, city)
                self.search_weather(city)
        except Exception:
            pass

    # ----------------- SPINNER + PROGRESS METHODS -----------------
    def start_spinner(self):
        """Start the animated loading spinner and progress bar."""
        self._spinner_running = True
        self.loading_label.config(text="Loading")
        self.progress.start(8)
        self._spinner_animation = itertools.cycle(["⏳", "⌛", "🔄"])
        self.animate_spinner()

    def animate_spinner(self):
        if self._spinner_running:
            icon = next(self._spinner_animation)
            self.loading_label.config(text=f"{icon} Loading...")
            self.root.after(300, self.animate_spinner)

    def stop_spinner(self):
        """Stop the loading spinner and progress bar."""
        self._spinner_running = False
        self.progress.stop()
        self.loading_label.config(text="")
