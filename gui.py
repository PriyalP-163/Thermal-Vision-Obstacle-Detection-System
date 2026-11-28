import tkinter as tk
from tkinter import filedialog
import main

def open_camera():
    main.run_camera()

def open_image():
    path = filedialog.askopenfilename()
    if path:
        main.run_image(path)

def open_video():
    path = filedialog.askopenfilename()
    if path:
        main.run_video(path)

root = tk.Tk()
root.title("Thermal Obstacle Detection System")
root.geometry("400x300")

label = tk.Label(root, text="Select Input Mode", font=("Arial", 16))
label.pack(pady=20)

tk.Button(root, text="Camera (Realtime)", command=open_camera, width=25, height=2).pack(pady=10)
tk.Button(root, text="Upload Image", command=open_image, width=25, height=2).pack(pady=10)
tk.Button(root, text="Upload Video", command=open_video, width=25, height=2).pack(pady=10)

root.mainloop()