"""Webcam Color Correction Application.

A tkinter-based GUI for real-time webcam color grading with
brightness, contrast, saturation, hue, gamma, white balance,
and per-channel RGB gain controls.
"""

import sys

try:
    import tkinter as tk
    from tkinter import ttk, simpledialog, messagebox
except ImportError:
    print("tkinter not found. Install it with: sudo apt install python3-tk")
    sys.exit(1)

import cv2
import numpy as np
from PIL import Image, ImageTk

import color
import presets


# Slider configuration: (key, label, min, max, default, resolution, is_float)
SLIDER_DEFS = [
    ("brightness", "Brightness", -100, 100, 0, 1, False),
    ("contrast", "Contrast", 0.0, 3.0, 1.0, 0.05, True),
    ("gamma", "Gamma", 0.1, 5.0, 1.0, 0.05, True),
    ("saturation", "Saturation", 0.0, 3.0, 1.0, 0.05, True),
    ("hue_shift", "Hue Shift", -90, 90, 0, 1, False),
    ("white_balance", "Temperature (K)", 2000, 10000, 6500, 100, False),
    ("r_gain", "Red Gain", 0.0, 2.0, 1.0, 0.05, True),
    ("g_gain", "Green Gain", 0.0, 2.0, 1.0, 0.05, True),
    ("b_gain", "Blue Gain", 0.0, 2.0, 1.0, 0.05, True),
]

PREVIEW_WIDTH = 640
PREVIEW_HEIGHT = 480


class WebcamApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Webcam Color Correction")
        self.root.minsize(950, 600)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.settings = presets.get_default_settings()
        self.cap = None
        self.photo = None
        self.sliders = {}

        self._detect_cameras()
        self._build_ui()

        if self.cameras:
            self._open_camera(self.cameras[0][0])

        self._update_frame()

    def _detect_cameras(self):
        """Probe for available cameras."""
        self.cameras = []
        for i in range(8):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                self.cameras.append((i, f"Camera {i}"))
                cap.release()

    def _build_ui(self):
        """Construct the full GUI layout."""
        # Top bar: camera selection
        top_frame = tk.Frame(self.root, padx=5, pady=5)
        top_frame.pack(fill=tk.X)

        tk.Label(top_frame, text="Camera:").pack(side=tk.LEFT)
        self.camera_var = tk.StringVar()
        camera_names = [name for _, name in self.cameras] or ["No camera found"]
        self.camera_dropdown = ttk.Combobox(
            top_frame,
            textvariable=self.camera_var,
            values=camera_names,
            state="readonly",
            width=20,
        )
        self.camera_dropdown.pack(side=tk.LEFT, padx=5)
        if self.cameras:
            self.camera_dropdown.current(0)
        self.camera_dropdown.bind("<<ComboboxSelected>>", self._on_camera_change)

        refresh_btn = tk.Button(
            top_frame, text="Refresh", command=self._refresh_cameras
        )
        refresh_btn.pack(side=tk.LEFT, padx=5)

        # Main area: preview on left, controls on right
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Preview panel
        preview_frame = tk.Frame(main_frame, bd=2, relief=tk.SUNKEN)
        preview_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.preview_label = tk.Label(preview_frame, bg="black")
        self.preview_label.pack(fill=tk.BOTH, expand=True)

        # Controls panel (scrollable)
        controls_outer = tk.Frame(main_frame, width=300)
        controls_outer.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        controls_outer.pack_propagate(False)

        canvas = tk.Canvas(controls_outer, highlightthickness=0)
        scrollbar = ttk.Scrollbar(controls_outer, orient=tk.VERTICAL, command=canvas.yview)
        self.controls_frame = tk.Frame(canvas)

        self.controls_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self.controls_frame, anchor=tk.NW)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Build sliders
        for key, label, smin, smax, default, resolution, is_float in SLIDER_DEFS:
            self._add_slider(key, label, smin, smax, default, resolution)

        # Bottom bar: preset controls
        bottom_frame = tk.Frame(self.root, padx=5, pady=5)
        bottom_frame.pack(fill=tk.X)

        tk.Button(bottom_frame, text="Reset Defaults", command=self._reset_defaults).pack(
            side=tk.LEFT, padx=2
        )
        tk.Button(bottom_frame, text="Save Preset", command=self._save_preset).pack(
            side=tk.LEFT, padx=2
        )

        tk.Label(bottom_frame, text="Load:").pack(side=tk.LEFT, padx=(10, 2))
        self.preset_var = tk.StringVar()
        self.preset_dropdown = ttk.Combobox(
            bottom_frame,
            textvariable=self.preset_var,
            values=presets.list_presets(),
            state="readonly",
            width=15,
        )
        self.preset_dropdown.pack(side=tk.LEFT, padx=2)
        tk.Button(bottom_frame, text="Load", command=self._load_preset).pack(
            side=tk.LEFT, padx=2
        )
        tk.Button(bottom_frame, text="Delete", command=self._delete_preset).pack(
            side=tk.LEFT, padx=2
        )

    def _add_slider(self, key, label, smin, smax, default, resolution):
        """Add a labeled slider to the controls panel."""
        frame = tk.Frame(self.controls_frame)
        frame.pack(fill=tk.X, padx=5, pady=3)

        value_label = tk.Label(frame, text=f"{label}: {default}", anchor=tk.W, width=22)
        value_label.pack(fill=tk.X)

        slider = tk.Scale(
            frame,
            from_=smin,
            to=smax,
            resolution=resolution,
            orient=tk.HORIZONTAL,
            showvalue=False,
            command=lambda val, k=key, lbl=value_label, name=label: self._on_slider_change(
                k, val, lbl, name
            ),
        )
        slider.set(default)
        slider.pack(fill=tk.X)

        self.sliders[key] = (slider, value_label, label)

    def _on_slider_change(self, key, value, label_widget, label_text):
        """Handle slider value changes."""
        value = float(value)
        if key in ("brightness", "hue_shift", "white_balance"):
            value = int(value)
        self.settings[key] = value
        label_widget.config(text=f"{label_text}: {value}")

    def _update_frame(self):
        """Read a frame, apply corrections, and display it."""
        if self.cap is not None and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                corrected = color.apply_all(frame, self.settings)
                rgb = cv2.cvtColor(corrected, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb)

                # Scale to fit preview area while maintaining aspect ratio
                label_w = self.preview_label.winfo_width()
                label_h = self.preview_label.winfo_height()
                if label_w > 1 and label_h > 1:
                    img_w, img_h = img.size
                    scale = min(label_w / img_w, label_h / img_h)
                    new_w = max(1, int(img_w * scale))
                    new_h = max(1, int(img_h * scale))
                    img = img.resize((new_w, new_h), Image.LANCZOS)

                self.photo = ImageTk.PhotoImage(img)
                self.preview_label.configure(image=self.photo)
        self.root.after(33, self._update_frame)

    def _open_camera(self, index):
        """Open a camera by index."""
        if self.cap is not None:
            self.cap.release()
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    def _on_camera_change(self, event):
        """Handle camera dropdown selection."""
        idx = self.camera_dropdown.current()
        if 0 <= idx < len(self.cameras):
            self._open_camera(self.cameras[idx][0])

    def _refresh_cameras(self):
        """Re-detect cameras and update dropdown."""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self._detect_cameras()
        names = [name for _, name in self.cameras] or ["No camera found"]
        self.camera_dropdown["values"] = names
        if self.cameras:
            self.camera_dropdown.current(0)
            self._open_camera(self.cameras[0][0])

    def _reset_defaults(self):
        """Reset all settings to defaults."""
        self.settings = presets.get_default_settings()
        self._sync_sliders()

    def _sync_sliders(self):
        """Update all slider positions to match current settings."""
        for key, (slider, label_widget, label_text) in self.sliders.items():
            value = self.settings[key]
            slider.set(value)
            label_widget.config(text=f"{label_text}: {value}")

    def _save_preset(self):
        """Prompt for a name and save the current settings."""
        name = simpledialog.askstring("Save Preset", "Preset name:")
        if name:
            name = name.strip()
            if name:
                presets.save_preset(name, self.settings)
                self.preset_dropdown["values"] = presets.list_presets()
                messagebox.showinfo("Saved", f"Preset '{name}' saved.")

    def _load_preset(self):
        """Load the selected preset."""
        name = self.preset_var.get()
        if not name:
            messagebox.showwarning("Load Preset", "Select a preset first.")
            return
        try:
            self.settings = presets.load_preset(name)
            self._sync_sliders()
        except FileNotFoundError:
            messagebox.showerror("Error", f"Preset '{name}' not found.")

    def _delete_preset(self):
        """Delete the selected preset."""
        name = self.preset_var.get()
        if not name:
            return
        if name == "default":
            messagebox.showwarning("Delete", "Cannot delete the default preset.")
            return
        if messagebox.askyesno("Delete Preset", f"Delete '{name}'?"):
            presets.delete_preset(name)
            self.preset_dropdown["values"] = presets.list_presets()
            self.preset_var.set("")

    def _on_close(self):
        """Clean up and exit."""
        if self.cap is not None:
            self.cap.release()
        self.root.destroy()

    def run(self):
        """Start the application."""
        self.root.mainloop()


if __name__ == "__main__":
    app = WebcamApp()
    app.run()
