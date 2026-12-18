import os
from PyQt6.QtGui import QImage

def convert_jpg_to_ico(jpg_path, ico_path):
    # Ensure assets directory exists
    os.makedirs(os.path.dirname(ico_path), exist_ok=True)
    
    # Load the JPG image using PyQt6
    img = QImage(jpg_path)
    if img.isNull():
        print(f"Gagal memuat gambar dari: {jpg_path}")
        return
        
    # Scale to 256x256 which is standard for high-res Windows Icons
    # (though .ico files usually hold multiple, Qt will save a decent one)
    img = img.scaled(256, 256)
    
    # Save as .ico
    success = img.save(ico_path, "ICO")
    if success:
        print(f"Berhasil membuat file icon di: {ico_path}")
    else:
        print("Gagal menyimpan file .ico")

if __name__ == "__main__":
    jpg_path = r"D:\project-radix-record\assets\icon.jpg"
    ico_path = r"d:\project-radix-record\assets\icon.ico"
    
    convert_jpg_to_ico(jpg_path, ico_path)
