import os
import re
import pdfplumber
import pdf_redactor
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinterdnd2 import TkinterDnD, DND_FILES
import threading

def extract_full_name(pdf_path):
    """ PDF'den 'Full Name :' ve 'Full Name:' bilgisini çıkarır. """
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                match = re.search(r"Full Name\s*:\s*(.+)", text)
                if match:
                    return match.group(1).strip()
    return None

def sanitize_filename(filename):
    """ Türkçe karakterlere izin verir ve diğer geçersiz karakterleri kaldırır. """
    return re.sub(r'[^a-zA-ZçÇğĞıİöÖşŞüÜ\s]', '', filename).strip()

def remove_text_from_pdf(input_pdf, output_pdf):
    """ PDF'den belirli metinleri kaldırır. """
    options = pdf_redactor.RedactorOptions()
    options.content_filters = [
    (re.compile(r"TEL:\s*\d+"), lambda m: ""),  
    (re.compile(r"P\.O\.BOX:\s*\d+[,/.\s\d]*"), lambda m: ""),
    (re.compile(r"M B D TOURISM L\.L\.C"), lambda m: ""),
    (re.compile(r"ﻡ\.ﻡ\.ﺫ\.ﺵ\s*ﺔﺣﺎﻴﺴﻠﻟ\s*ﻱﺩ\s*ﻲﺑ\s*ﻡﺍ"), lambda m: ""),  # Arapça eski versiyon
    (re.compile(r"م\.م\.ذ\s*ﺔﺣﺎﯿﺴﻠﻟ\s*نﺎﻛرأ"), lambda m: ""),  # Yeni Arapça versiyon
    (re.compile(r"م\.م\.ذ\s*ةحايسلل\s*ناكرأ"), lambda m: ""),  # Yeni silinecek yazı
    (re.compile(r"Tel\s*(?:no)?:?\s*\+?\d{1,3}[-\s]?\d{1,4}[-\s]?\d{4,}"), lambda m: ""),  # Tel ve Tel no kaldırma
    (re.compile(r",?\s*Mob[:\s]*\+?\d{1,3}[-\s]?\d{1,4}[-\s]?\d{4,}"), lambda m: ""),  # ", Mob" ile başlayanları sil
    (re.compile(r"Arkan\s*Tourism\s*LLC", re.IGNORECASE), lambda m: ""),  # Arkan Tourism LLC kaldırma
    (re.compile(r",?\s*Mob\s*\+971\s*54\s*560\s*4204"), lambda m: ""),  # Yeni silinecek yazı
]



    options.input_stream = input_pdf
    options.output_stream = output_pdf

    pdf_redactor.redactor(options)

def process_pdf(original_path, output_dir):
    """ PDF'den belirli metinleri siler ve 'Full Name' değerine göre adlandırır. """
    temp_pdf = os.path.join(output_dir, "temp_cleaned.pdf")
    
    # PDF içinden 'Full Name' bilgisini al
    full_name = extract_full_name(original_path)

    # Metinleri temizle
    remove_text_from_pdf(original_path, temp_pdf)

    if full_name:
        sanitized_full_name = sanitize_filename(full_name)
        new_filename = f"{sanitized_full_name}.pdf"
        new_path = os.path.join(output_dir, new_filename)
        
        # Geçici dosyayı yeni isimle kaydet
        os.rename(temp_pdf, new_path)
        print(f"✅ Dosya temizlendi ve {new_filename} olarak kaydedildi!")
    else:
        error_dir = os.path.join(output_dir, "Kontrol Ediniz")
        os.makedirs(error_dir, exist_ok=True)
        error_path = os.path.join(error_dir, os.path.basename(original_path))
        os.rename(temp_pdf, error_path)
        print(f"⚠ 'Full Name' bulunamadı. Dosya {error_path} olarak kaydedildi.")

def start_processing(files):
    def process():
        script_dir = os.path.dirname(os.path.abspath(__file__))
        output_dir = os.path.join(script_dir, "Çıktılar")
        os.makedirs(output_dir, exist_ok=True)
        
        for file in files:
            process_pdf(file, output_dir)
        
        messagebox.showinfo("Tamamlandı", "PDF dosyaları başarıyla işlendi ve 'Çıktılar' klasörüne kaydedildi.")
    
    threading.Thread(target=process).start()

def add_files():
    files = filedialog.askopenfilenames(filetypes=[("PDF files", "*.pdf")])
    for file in files:
        if file not in file_listbox.get(0, tk.END):
            file_listbox.insert(tk.END, file)

def on_drop(event):
    files = root.tk.splitlist(event.data)
    for file in files:
        if file not in file_listbox.get(0, tk.END):
            file_listbox.insert(tk.END, file)

def create_gui():
    global root
    root = TkinterDnD.Tk()
    root.title("PDF İşleme Arayüzü")
    
    frame = tk.Frame(root)
    frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
    
    instructions = tk.Label(frame, text="PDF dosyalarını sürükleyip bırakın veya 'Dosya Ekle' butonuna tıklayın.")
    instructions.pack(pady=5)
    
    global file_listbox
    file_listbox = tk.Listbox(frame, selectmode=tk.MULTIPLE)
    file_listbox.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
    
    add_button = tk.Button(frame, text="Dosya Ekle", command=add_files)
    add_button.pack(pady=5)
    
    start_button = tk.Button(frame, text="İşlemi Başlat", command=lambda: start_processing(file_listbox.get(0, tk.END)))
    start_button.pack(pady=5)
    
    root.drop_target_register(DND_FILES)
    root.dnd_bind('<<Drop>>', on_drop)
    
    root.mainloop()

if __name__ == "__main__":
    create_gui()
