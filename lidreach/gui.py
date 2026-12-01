"""Compact desktop controls. Tk's platform themes, no custom window chrome."""
import ipaddress
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import font, messagebox, ttk
import webbrowser

from .power import backend
from .session import Session

DURATIONS = {'30 minutes': 30, '1 hour': 60, '2 hours': 120,
             '4 hours': 240, '8 hours': 480}
GUIDES = {
    'linux': ('Enable Remote Desktop in GNOME Settings, or set up your desktop server. Some desktops handle the lid separately.', 'https://help.gnome.org/gnome-help/remote-login.html'),
    'macos': ('Enable Screen Sharing in System Settings. Closed-lid access requires compatible clamshell conditions.', 'https://support.apple.com/en-mt/guide/mac-help/mh11848/mac/1000'),
    'windows': ('Enable Remote Desktop on a supported Windows edition. In Power Options, review the plugged-in lid action. Restore any manual changes afterward.', 'https://support.microsoft.com/en-au/windows/experience/connectivity-networking/how-to-use-remote-desktop'),
}
LID_NOTICE = {
    'linux': 'Your desktop may still suspend or lose its display.',
    'macos': 'A power request alone cannot prevent lid-triggered sleep.',
    'windows': 'Review the plugged-in lid action in Windows Power Options first.',
}


def check_network():
    cmd = shutil.which('tailscale')
    if not cmd:
        return 'Tailscale not found on PATH', None
    try:
        result = subprocess.run([cmd, 'ip', '-4'], capture_output=True, text=True,
                                timeout=5, check=False,
                                **({'creationflags': subprocess.CREATE_NO_WINDOW}
                                   if sys.platform == 'win32' else {}))
        if result.returncode or not result.stdout.strip():
            return 'No private address found', None
        return 'Private address', str(ipaddress.IPv4Address(result.stdout.strip().splitlines()[0]))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return 'Could not check Tailscale', None


def select_theme(platform, available, current):
    """Prefer the host OS theme. Never force a foreign native theme."""
    preferences = {'macos': ('aqua',), 'windows': ('vista', 'xpnative', 'winnative'),
                   'linux': ('clam',)}[platform]
    return next((name for name in preferences if name in available), current)


def configure_style(root, platform):
    style = ttk.Style(root)
    theme = select_theme(platform, style.theme_names(), style.theme_use())
    style.theme_use(theme)
    if platform == 'linux' and theme == 'clam':
        # Tk has no GTK/Qt theme bridge. Restrained flat fallback; keep OS font.
        surface, ink, border = '#f4f3f1', '#242424', '#aaa9a6'
        style.configure('.', background=surface, foreground=ink)
        style.configure('TFrame', background=surface)
        style.configure('TLabel', background=surface, foreground=ink)
        style.configure('TButton', padding=(12, 7), background='#e8e7e5',
                        bordercolor=border, relief='flat')
        style.map('TButton', background=[('disabled', '#e5e4e2'), ('pressed', '#d5d4d2'), ('active', '#dedddb')])
        style.configure('Primary.TButton', background='#285a8e', foreground='#ffffff',
                        bordercolor='#285a8e', padding=(14, 8))
        style.map('Primary.TButton', background=[('disabled', '#d6d6d6'), ('pressed', '#1c426a'), ('active', '#234e7b')],
                  foreground=[('disabled', '#565656'), ('!disabled', '#ffffff')])
        style.configure('TCombobox', padding=4, fieldbackground=surface)
        root.configure(background=surface)
    # Native themes use their own button fills, focus rings and system fonts.
    return style


class App:
    def __init__(self, root):
        self.root = root
        self.name = backend(sys.platform)
        self.session = None
        self.closing = False
        self.results = queue.Queue()
        self.connection = None
        self.ip = None
        self.network_status = 'Not checked'
        self.checking = False
        self.last_error = None
        self.timer = None
        self.style = configure_style(root, self.name)
        root.title('LidReach')
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.duration = tk.StringVar(value='1 hour')
        self.status = tk.StringVar(value='Normal power mode')
        self.detail = tk.StringVar(value='')
        self.action_text = tk.StringVar(value='Keep awake')
        self.title_font = font.nametofont('TkDefaultFont').copy()
        self.title_font.configure(size=16 if self.name == 'macos' else 15, weight='bold')
        self.section_font = font.nametofont('TkDefaultFont').copy()
        self.section_font.configure(weight='bold')
        self.body = ttk.Frame(root, padding=24 if self.name != 'macos' else 28)
        self.body.pack(fill='both', expand=True)
        self.body.columnconfigure(0, weight=1)
        self._build_main()
        self._build_menu()
        root.update_idletasks()
        # Base size on widgets/font metrics, not a fixed-height scrolling dashboard.
        root.minsize(max(root.winfo_reqwidth(), 340), root.winfo_reqheight())
        root.resizable(True, False)
        self.action.focus_set()
        self.tick()

    def _build_main(self):
        mac = self.name == 'macos'
        anchor = 'center' if mac else 'w'
        ttk.Label(self.body, textvariable=self.status, font=self.title_font,
                  anchor=anchor, justify='center' if mac else 'left',
                  wraplength=380).grid(row=0, column=0, sticky='ew')
        self.detail_label = ttk.Label(self.body, textvariable=self.detail, anchor=anchor,
                                      justify='center' if mac else 'left', wraplength=380)
        # Reserve a single text line for state changes; no marketing subtitle.
        self.detail_label.grid(row=1, column=0, sticky='ew', pady=(2, 2))
        options = ttk.Frame(self.body)
        options.grid(row=2, column=0, sticky='' if mac else 'ew', pady=(4, 14))
        ttk.Label(options, text='Duration:').pack(side='left', padx=(0, 10))
        self.duration_box = ttk.Combobox(options, textvariable=self.duration,
                                         values=tuple(DURATIONS), state='readonly', width=14)
        self.duration_box.pack(side='left')
        actions = ttk.Frame(self.body)
        actions.grid(row=3, column=0, sticky='ew')
        self.action = ttk.Button(actions, textvariable=self.action_text, command=self.toggle,
                                 style='Primary.TButton' if self.name == 'linux' else 'TButton',
                                 default='active', takefocus=True)
        setup = ttk.Button(actions, text='Connection setup…', command=self.open_connection, takefocus=True)
        if mac:
            self.action.pack(side='right')
            setup.pack(side='left', padx=(0, 12))
        elif self.name == 'windows':
            setup.pack(side='left', padx=(0, 16))
            self.action.pack(side='right')
        else:
            self.action.pack(fill='x')
            setup.pack(anchor='center', pady=(8, 0))
        self.root.bind('<Return>', self._return)

    def _return(self, event):
        if event.widget == self.action and not self.action.instate(['disabled']):
            self.action.invoke()
            return 'break'
        return None

    def _build_menu(self):
        # macOS puts application actions in the system menu bar, not in window chrome.
        if self.name == 'macos':
            menu = tk.Menu(self.root)
            app_menu = tk.Menu(menu, name='apple', tearoff=False)
            app_menu.add_command(label='About LidReach', command=self.about)
            menu.add_cascade(label='LidReach', menu=app_menu)
            self.root.configure(menu=menu)
            self.root.createcommand('tk::mac::Quit', self.close)
        else:
            # No always-visible menubar on a two-action utility.
            self.root.bind('<F1>', lambda _event: self.open_connection())

    def about(self):
        messagebox.showinfo('About LidReach', 'LidReach desktop preview\nMIT License', parent=self.root)

    def toggle(self):
        if self.closing:
            return
        if self.session:
            self.stop()
            return
        if not messagebox.askokcancel('Before you start',
                'Plug in your laptop and leave it on a ventilated surface. Never put it in a bag while awake.',
                detail=LID_NOTICE[self.name] + '\nTest remote access before closing the lid.',
                parent=self.root, default=messagebox.CANCEL):
            return
        session = Session()
        try:
            session.start(DURATIONS[self.duration.get()])
        except (ValueError, KeyError, RuntimeError) as exc:
            self.show_failure(str(exc))
            return
        self.session = session
        self.last_error = None
        self.duration_box.configure(state='disabled')
        self.status.set('Starting…')
        self.detail.set('')
        self.action_text.set('Stop')

    def stop(self):
        if self.session:
            self.session.stop()
            self.status.set('Stopping…')
            self.detail.set('')
            self.action.state(['disabled'])

    def show_failure(self, error):
        self.last_error = error
        self.status.set('Could not keep awake')
        self.detail.set('Check system permissions and try again.')
        if not self.closing:
            messagebox.showerror('Power request failed', 'Check system permissions and try again.',
                                 detail=error[:1200], parent=self.root)

    def open_connection(self):
        if self.closing:
            return
        if self.connection and self.connection.winfo_exists():
            self.connection.lift()
            return
        dialog = tk.Toplevel(self.root)
        self.connection = dialog
        dialog.title('Connection setup')
        dialog.transient(self.root)
        dialog.protocol('WM_DELETE_WINDOW', self.close_connection)
        dialog.bind('<Escape>', lambda _event: self.close_connection())
        panel = ttk.Frame(dialog, padding=20)
        panel.pack(fill='both', expand=True)
        panel.columnconfigure(0, weight=1)
        ttk.Label(panel, text='1. Private network', font=self.section_font).grid(row=0, column=0, sticky='w')
        ttk.Label(panel, text='Sign in to Tailscale on both devices.', wraplength=340).grid(row=1, column=0, sticky='w', pady=(4, 8))
        row = ttk.Frame(panel)
        row.grid(row=2, column=0, sticky='ew')
        self.network_label = ttk.Label(row, text=self.network_status, wraplength=300)
        self.network_label.pack(side='left', fill='x', expand=True)
        self.copy = ttk.Button(row, text='Copy address', command=self.copy_ip)
        self.copy.pack(side='right')
        self.copy.state(['disabled'] if not self.ip else ['!disabled'])
        row = ttk.Frame(panel)
        row.grid(row=3, column=0, sticky='w', pady=(6, 16))
        self.refresh = ttk.Button(row, text='Check again', command=self.scan)
        self.refresh.pack(side='left', padx=(0, 8))
        ttk.Button(row, text='Get Tailscale…', command=lambda: self.open_url('https://tailscale.com/download')).pack(side='left')
        ttk.Separator(panel).grid(row=4, column=0, sticky='ew', pady=(0, 14))
        ttk.Label(panel, text='2. Remote desktop', font=self.section_font).grid(row=5, column=0, sticky='w')
        ttk.Label(panel, text=GUIDES[self.name][0], wraplength=340, justify='left').grid(row=6, column=0, sticky='w', pady=(5, 8))
        ttk.Button(panel, text='Open setup guide…', command=lambda: self.open_url(GUIDES[self.name][1])).grid(row=7, column=0, sticky='w')
        ttk.Separator(panel).grid(row=8, column=0, sticky='ew', pady=14)
        ttk.Label(panel, text='3. Test from your phone', font=self.section_font).grid(row=9, column=0, sticky='w')
        ttk.Label(panel, text='Connect with a remote desktop app before closing the lid. Test the connection yourself.',
                  wraplength=340, justify='left').grid(row=10, column=0, sticky='w', pady=(5, 14))
        done = ttk.Button(panel, text='Done', command=self.close_connection, default='active')
        done.grid(row=11, column=0, sticky='e')
        dialog.update_idletasks()
        dialog.minsize(dialog.winfo_reqwidth(), dialog.winfo_reqheight())
        dialog.resizable(True, False)
        dialog.grab_set()
        done.focus_set()
        self.render_network()
        self.scan()

    def close_connection(self):
        if self.connection:
            self.connection.destroy()
            self.connection = None
            self.root.focus_set()

    def open_url(self, url):
        try:
            opened = webbrowser.open(url)
        except (OSError, webbrowser.Error):
            opened = False
        if not opened:
            messagebox.showinfo('Open in your browser', url, parent=self.connection or self.root)

    def scan(self):
        if self.checking:
            return
        self.checking = True
        self.ip = None
        self.network_status = 'Checking…'
        self.render_network()
        threading.Thread(target=lambda: self.results.put(check_network()), daemon=True).start()

    def render_network(self):
        if not self.connection or not self.connection.winfo_exists():
            return
        self.network_label.configure(text=self.ip or self.network_status)
        self.copy.state(['!disabled'] if self.ip else ['disabled'])
        self.refresh.state(['disabled'] if self.checking else ['!disabled'])

    def copy_ip(self):
        if self.ip:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.ip)
            self.root.update_idletasks()
            self.network_label.configure(text=f'{self.ip} (copied)')

    def tick(self):
        try:
            self.network_status, self.ip = self.results.get_nowait()
            self.checking = False
            self.render_network()
        except queue.Empty:
            pass
        s = self.session
        if s and s.finished.is_set():
            self.session = None
            self.duration_box.configure(state='readonly')
            self.action_text.set('Keep awake')
            self.action.state(['!disabled'])
            self.status.set('Normal power mode')
            self.detail.set('')
            if s.error:
                self.show_failure(s.error)
        elif s and s.started.is_set() and not s.stop_event.is_set():
            self.status.set('Power request active')
            h, rem = divmod(s.remaining, 3600)
            m, sec = divmod(rem, 60)
            self.detail.set(f'{h:d}:{m:02d}:{sec:02d} remaining' if h else f'{m:d}:{sec:02d} remaining')
        if self.closing and not self.session:
            self.destroy()
            return
        self.timer = self.root.after(200, self.tick)

    def close(self):
        if self.closing:
            return
        if self.session:
            if not messagebox.askyesno('Stop keeping awake?', 'Closing LidReach releases its power request.', parent=self.root, default=messagebox.NO):
                return
            self.closing = True
            self.close_connection()
            self.stop()
        else:
            self.destroy()

    def destroy(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
