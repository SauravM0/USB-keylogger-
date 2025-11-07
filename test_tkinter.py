#!/usr/bin/env python3
"""Test if tkinter windows are visible."""

import tkinter as tk
from tkinter import messagebox

print("Creating a simple tkinter window...")
print("If you don't see a window, there's a tkinter/Windows issue.")

root = tk.Tk()
root.title("Test Window - Do You See This?")
root.geometry("400x300")

# Try multiple methods to make it visible
root.lift()
root.attributes('-topmost', True)
root.focus_force()
root.update()

label = tk.Label(root, text="If you see this window, tkinter is working!\n\nClick the button below.", 
                 font=('Arial', 14), pady=50)
label.pack()

def on_click():
    messagebox.showinfo("Success", "Tkinter is working!")
    root.quit()

button = tk.Button(root, text="I Can See This Window!", command=on_click, 
                   font=('Arial', 12), bg='green', fg='white', padx=20, pady=10)
button.pack()

print("Window should be visible now...")
print("If you can't see it, check your taskbar for a Python window.")

root.mainloop()
