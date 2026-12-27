"""Desktop chat window for the agent in ai.py. Run with:  python app.py"""
import os
import threading
import tkinter as tk
from tkinter import scrolledtext

from google import genai

import ai  # your agent file: keep it in the same folder

BG, PANEL, TEXT, ACCENT = "#14232b", "#1d323d", "#e8f1f2", "#5cc8b5"


class ChatApp:
    def __init__(self, root):
        self.root = root
        self.client = None
        self.previous_id = None
        self.busy = False

        root.title("Cybersecurity Assistant")
        root.geometry("800x600")
        root.minsize(450, 350)
        root.configure(bg=BG)

        top = tk.Frame(root, bg=BG)
        top.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(top, text="Cybersecurity Assistant", bg=BG, fg=TEXT,
                 font=("Segoe UI", 15, "bold")).pack(side="left")
        self.new_btn = tk.Button(top, text="New chat", command=self.new_chat)
        self.new_btn.pack(side="right")

        # Bottom bar is packed before the chat box so resizing never hides it
        bottom = tk.Frame(root, bg=BG)
        bottom.pack(side="bottom", fill="x", padx=12, pady=(6, 12))
        self.send_btn = tk.Button(bottom, text="Send", width=10, command=self.send)
        self.send_btn.pack(side="right", fill="y", padx=(8, 0))
        self.entry = tk.Text(bottom, height=3, wrap="word", bg=PANEL, fg=TEXT,
                             insertbackground=TEXT, font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self.on_enter)

        self.chat = scrolledtext.ScrolledText(
            root, wrap="word", state="disabled", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 11), padx=10, pady=10)
        self.chat.pack(fill="both", expand=True, padx=12)
        self.chat.tag_config("name", foreground=ACCENT, font=("Segoe UI", 11, "bold"))

        self.entry.focus()

    def add(self, name, text):
        self.chat.configure(state="normal")
        self.chat.insert("end", f"{name}\n", "name")
        self.chat.insert("end", f"{text}\n\n")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def on_enter(self, event):
        if event.state & 0x0001:  # Shift+Enter adds a new line
            return None
        self.send()
        return "break"

    def set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.send_btn.configure(state=state, text="Thinking..." if busy else "Send")
        self.new_btn.configure(state=state)

    def send(self):
        prompt = self.entry.get("1.0", "end").strip()
        if not prompt or self.busy:
            return
        self.entry.delete("1.0", "end")
        self.add("You", prompt)
        self.set_busy(True)
        # Run the request in the background so the window doesn't freeze
        threading.Thread(target=self.ask, args=(prompt,), daemon=True).start()

    def ask(self, prompt):
        try:
            if self.client is None:
                key = os.getenv("GEMINI_API_KEY") or getattr(ai, "API_KEY", None)
                self.client = genai.Client(api_key=key)
            kwargs = {"model": ai.MODEL, "input": prompt,
                      "system_instruction": ai.SYSTEM_PROMPT}
            if self.previous_id:
                kwargs["previous_interaction_id"] = self.previous_id
            interaction = self.client.interactions.create(**kwargs)
            self.previous_id = interaction.id

            reply = getattr(interaction, "output_text", None)
            if not reply and getattr(interaction, "outputs", None):
                reply = "".join(
                    getattr(part, "text", "")
                    for output in interaction.outputs
                    for part in getattr(output, "content", []))
            name, text = "Assistant", reply or "No text response received."
        except Exception as e:
            name, text = "Error", str(e)
        self.root.after(0, self.show, name, text)

    def show(self, name, text):
        self.add(name, text)
        self.set_busy(False)

    def new_chat(self):
        self.previous_id = None
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")


if __name__ == "__main__":
    window = tk.Tk()
    ChatApp(window)
    window.mainloop()