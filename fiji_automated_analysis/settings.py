"""Application settings dialog."""
import queue
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from . import __version__, maintenance, native_install


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Settings")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()
        self.tag = None
        self.busy = False
        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"Fiji Automated Base Analysis  {__version__}").pack(anchor="w")
        self.status = tk.StringVar(value="Updates are provided by the project's GitHub releases.")
        ttk.Label(frame, textvariable=self.status, wraplength=420).pack(anchor="w", pady=10)
        actions = ttk.Frame(frame)
        actions.pack(fill="x")
        self.check = ttk.Button(actions, text="Check for updates", command=self.check_update)
        self.check.pack(side="left")
        self.install = ttk.Button(actions, text="Install update", command=self.install_update)
        self.install.pack(side="left", padx=8)
        self.install.state(["disabled"])
        ttk.Separator(frame).pack(fill="x", pady=14)
        self.remove = ttk.Button(frame, text="Uninstall application…", command=self.uninstall)
        self.remove.pack(anchor="w")
        self.protocol("WM_DELETE_WINDOW", self.close)

    def close(self):
        if not self.busy:
            self.destroy()

    def run(self, status, action, finished):
        self.busy = True
        self.status.set(status)
        for button in (self.check, self.install, self.remove):
            button.state(["disabled"])
        results = queue.Queue()

        def worker():
            try:
                results.put((True, action()))
            except Exception as exc:
                results.put((False, str(exc)))

        def poll():
            try:
                ok, value = results.get_nowait()
            except queue.Empty:
                self.after(100, poll)
                return
            self.busy = False
            self.check.state(["!disabled"])
            self.remove.state(["!disabled"])
            if self.tag:
                self.install.state(["!disabled"])
            if ok:
                finished(value)
            else:
                self.status.set(value)
                messagebox.showerror("Application settings", value, parent=self)

        threading.Thread(target=worker, daemon=False).start()
        self.after(100, poll)

    def check_update(self):
        self.tag = None

        def found(tag):
            self.tag = tag
            if tag:
                self.status.set(f"Version {tag} is available.")
                self.install.state(["!disabled"])
            else:
                self.status.set("No newer published release is available.")

        self.run("Checking GitHub releases…", maintenance.latest_update, found)

    def install_update(self):
        tag = self.tag
        if not tag or not messagebox.askyesno(
            "Install update", f"Install version {tag}? "
            "The application will close when the update finishes.", parent=self
        ):
            return

        def updated(_):
            if getattr(sys, "frozen", False) and sys.platform == "win32":
                self.master.destroy()
                return
            messagebox.showinfo("Update installed", "Open the application again to use "
                                f"version {tag}.", parent=self)
            self.master.destroy()

        self.run(f"Installing {tag}…", lambda: maintenance.maintain(tag), updated)

    def uninstall(self):
        if not messagebox.askyesno(
            "Uninstall application",
            f"Remove the application from\n{native_install.location() if getattr(sys, 'frozen', False) else maintenance.ROOT}?\n\n"
            "Your images, ROI files, results, custom macros, Fiji installation, and Python "
            "environment will be kept.", icon="warning", default="no", parent=self
        ):
            return

        def removed(skipped):
            if getattr(sys, "frozen", False) and sys.platform == "win32":
                self.master.destroy()
                return
            message = "Application files removed. The application will now close."
            if skipped:
                message += "\nLocally edited files kept:\n" + "\n".join(skipped)
            messagebox.showinfo("Uninstall complete", message, parent=self)
            self.master.destroy()

        self.run("Removing application files…", maintenance.maintain, removed)
