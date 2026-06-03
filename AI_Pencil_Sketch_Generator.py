# ----------- IMPORTS -----------
import cv2
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import random
import sqlite3
import hashlib

#------------ DATABASE -------------
conn = sqlite3.connect("users.db")
cursor = conn.cursor()
cursor.execute("""CREATE TABLE IF NOT EXISTS users ( id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
conn.commit()

# ----------- IMAGE HISTORY TABLE ----------
cursor.execute("""CREATE TABLE IF NOT EXISTS images(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,file_path TEXT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(user_id) REFERENCES users(id))""")
conn.commit()

# ----------- DATABASE FUNCTIONS -----------
def user_exists(username):
    cursor.execute("SELECT * FROM users WHERE username=?",(username,))
    return cursor.fetchone() is not None

def create_user(username,password):
    cursor.execute("INSERT INTO users (username,password) VALUES(?,?)",(username,hash_password(password)))
    conn.commit()

def validate_user(username,password):
    cursor.execute("SELECT * FROM users WHERE username=? AND password=?",(username,hash_password(password)))
    return cursor.fetchone()

def get_user_id(username):
    cursor.execute("SELECT id FROM users WHERE username=?",(username,))
    result = cursor.fetchone()
    return result[0] if result else None

# ----------- GLOBAL VARIABLES -----------
img_array_global = None
current_user = ""

# ----------- HASH PASSWORD --------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

#------------ REGISTER WINDOW -------------
def register_window():
    for widget in root.winfo_children():
        if isinstance(widget, tk.Toplevel):
            widget.destroy()
    win = tk.Toplevel(root)
    win.title("Register")
    win.state("zoomed")
    win.configure(bg="#1e1e2f")

    generated_otp=""
    def generate_otp():
        nonlocal generated_otp
        generated_otp = str(random.randint(1000,9999))
        messagebox.showinfo("OTP Generated",f"Your OTP is: {generated_otp}")
        

    frame = tk.Frame(win, bg="#2c2c3c", bd=5, relief="ridge")
    frame.place(relx=0.5, rely=0.5, anchor="center", width=400, height=400)

    tk.Label(frame, text="Register", font=("Arial", 18, "bold"),
             fg="white", bg="#2c2c3c").pack(pady=15)

    tk.Label(frame, text="Username", bg="#2c2c3c", fg="#ccc").pack()
    username_entry = tk.Entry(frame)
    username_entry.pack(pady=5)

    tk.Label(frame, text="Password", bg="#2c2c3c", fg="#ccc").pack()
    password_entry = tk.Entry(frame, show="*")
    password_entry.pack(pady=5)

    tk.Label(frame, text="Enter OTP", bg="#2c2c3c", fg="#ccc").pack()
    otp_entry = tk.Entry(frame)
    otp_entry.pack(pady=5)

    tk.Button(frame, text="Generate OTP",command=generate_otp,bg="#FF9800",fg="white",width=25).pack(pady=5)

    def register():
        if username_entry.get() == "" or password_entry.get() == "":
            messagebox.showerror("Error", "Fields cannot be empty")
            return

        if generated_otp =="":
            messagebox.showerror("Error","Generate OTP First")
            return
        
        if otp_entry.get() == generated_otp:
            if user_exists(username_entry.get()):
                messagebox.showerror("Error","Username already exists")
                return
            create_user(username_entry.get(),password_entry.get())
            messagebox.showinfo("Success","Registered Successfully")
            win.destroy()
            login_window()
        else:
            messagebox.showerror("Error","Invalid OTP")

    tk.Button(frame, text="Register", command=register,
              bg="#009688", fg="white", width=25).pack(pady=10)

#------------ LOGIN WINDOW --------------
def login_window():
    for widget in root.winfo_children():
        if isinstance(widget, tk.Toplevel):
            widget.destroy()
    win = tk.Toplevel(root)
    win.title("Login")
    win.state("zoomed")
    win.configure(bg="#1e1e2f")

    frame = tk.Frame(win, bg="#2c2c3c", bd=5, relief="ridge")
    frame.place(relx=0.5, rely=0.5, anchor="center", width=400, height=350)

    tk.Label(frame, text="Login", font=("Arial", 18, "bold"),
             fg="white", bg="#2c2c3c").pack(pady=15)

    tk.Label(frame, text="Username", bg="#2c2c3c", fg="#ccc").pack()
    username_entry = tk.Entry(frame)
    username_entry.pack(pady=5)

    tk.Label(frame, text="Password", bg="#2c2c3c", fg="#ccc").pack()
    password_entry = tk.Entry(frame, show="*")
    password_entry.pack(pady=5)

    def login():
        if username_entry.get() == "" or password_entry.get() == "":
            messagebox.showerror("Error", "Enter credentials")
            return
        
        result = validate_user(username_entry.get(),password_entry.get())
        
        if result:
            global current_user
            current_user = username_entry.get()
            messagebox.showinfo("Success", "Login Successful")
            win.destroy()
            root.deiconify()
            root.state("zoomed")

            welcome_label.config(text=f"Welcome, {current_user}")
        else:
            messagebox.showerror("Error", "Invalid Credentials")

    tk.Button(frame, text="Login", command=login, bg="#9C27B0", fg="white", width=25).pack(pady=10)
    tk.Button(frame, text="New User? Register",command=lambda: [win.destroy(), register_window()],bg="#009688",fg="white",width=25).pack(pady=5)

# ----------- IMAGE PROCESSING -----------
def process_image(path):
    global img_array_global

    img = cv2.imread(path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    scale = 300 / max(h, w)
    gray = cv2.resize(gray, (int(w*scale),int(h*scale)))
    inv = 255 - gray
    blur = cv2.GaussianBlur(inv, (21, 21), 0)
    sketch = cv2.divide(gray, 255 - blur, scale=256)
    sketch = cv2.equalizeHist(sketch)
    sketch = cv2.convertScaleAbs(sketch, alpha=1.2,beta=-10)
    edges =  cv2.Canny(gray, 100, 150)
    sketch = cv2.addWeighted(sketch, 0.9, edges, 0.2, 0)
    sketch = cv2.GaussianBlur(sketch, (3,3), 0)
    
    img_array_global = sketch

# ----------- THREAD FUNCTION -----------
def start_drawing():
    if img_array_global is None:
        messagebox.showerror("Error", "Process image first!")
        return

    new_window = tk.Toplevel(root)
    new_window.transient(root)
    new_window.grab_set()
    new_window.title("Sketch Output")
    new_window.state("zoomed")
    new_window.configure(bg="#1e1e2f")

    frame = tk.Frame(new_window, bg="#2c2c3c", bd=5, relief="ridge")
    frame.place(relx=0.5, rely=0.5, anchor="center", width=500, height=550)

    tk.Label(frame, text="Sketch Preview", font=("Arial", 16, "bold"),bg="#2c2c3c", fg="white").pack(pady=10)

    img = Image.fromarray(img_array_global)
    img = img.resize((350,350))
    img_tk = ImageTk.PhotoImage(img)

    lbl = tk.Label(frame, image=img_tk, bg="#2c2c3c")
    lbl.image = img_tk
    lbl.pack(pady=10)

    tk.Button(frame, text="Save Image",command=lambda: save_image(new_window),bg="#4CAF50", fg="white", width=25).pack(pady=5)

    new_window.focus_force()
    def go_back():
        new_window.destroy()
        root.focus_force()

    tk.Button(frame, text="Back to Main",command=go_back,bg="#2196F3", fg="white", width=25).pack(pady=5)
    

#---------- SAVE IMAGE ----------
def save_image(parent_window):
    if img_array_global is None:
        messagebox.showerror("Error", "No image to save")
        return
    file = filedialog.asksaveasfilename(parent=parent_window,defaultextension=".png", filetypes=[("PNG Files","*.png"),("JPG Files","*.jpg")])
    if file:
        cv2.imwrite(file,img_array_global)
        user_id = get_user_id(current_user)
        cursor.execute("INSERT INTO images(user_id,file_path) VALUES(?,?)",(user_id,file))
        conn.commit()
        messagebox.showinfo("Saved", "Image saved successfully",parent=parent_window)
        parent_window.lift()

# ----------- LOGOUT --------------
def logout():
    global current_user
    current_user =""

    welcome_label.config(text="Welcome")
    root.withdraw()
    login_window()
# ----------- GUI -----------
def upload_image():
    global image_path
    file = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
    
    if file:
        process_image(file)
        messagebox.showinfo("Success", "Image Ready!")

root = tk.Tk()
root.configure(bg="#1e1e2f")
root.title("AI Sketch Engine")
root.state("zoomed")

root.withdraw()

main_frame = tk.Frame(root, bg="#2c2c3c", bd=5, relief="ridge")
main_frame.place(relx=0.5,rely=0.5,anchor="center",width=350,height=300)
welcome_label = tk.Label(main_frame,text="Welcome", font=("Arial", 12, "bold"), fg="#4CAF50", bg="#2c2c3c")
welcome_label.pack(pady=5)


tk.Label(main_frame, text="AI Pencil Sketch Generator", font=("Arial", 18, "bold"),fg="white", bg="#2c2c3c").pack(pady=15)
tk.Label(main_frame, text="Convert Image to Realistic  Pencil Sketch",font=("Arial",10),bg="#2c2c3c",fg="#cccccc").pack()

tk.Button(main_frame, text="Upload & Process", command=upload_image,bg="#4CAF50",fg="white",activebackground="#45a049",width=25,height=1).pack(pady=8)
tk.Button(main_frame, text="Draw Sketch", command=start_drawing,bg="#2196F3",fg="white",width=25).pack(pady=8)
tk.Button(main_frame, text="Logout", command=logout, bg="#9C27B0",fg="white",width=25).pack(pady=8)

login_window()

def on_closing():
    conn.close()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_closing)

root.mainloop()

