"""
🚀 Space Face Gallery
Ứng dụng nhận dạng khuôn mặt trong không gian vũ trụ
Di chuyển các tấm ảnh bằng chuột, nhận dạng khuôn mặt real-time
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import cv2
import numpy as np
from PIL import Image, ImageTk, ImageFilter, ImageEnhance
import random
import math
import threading
import time
import os


# ─────────────────────────────────────────────
#  Hạt sao (particle) bay trong nền
# ─────────────────────────────────────────────
class Star:
    def __init__(self, canvas_w, canvas_h):
        self.canvas_w = canvas_w
        self.canvas_h = canvas_h
        self.reset()

    def reset(self):
        self.x = random.randint(0, self.canvas_w)
        self.y = random.randint(0, self.canvas_h)
        self.size = random.uniform(0.5, 2.5)
        self.speed = random.uniform(0.2, 1.2)
        self.brightness = random.randint(150, 255)
        self.twinkle_phase = random.uniform(0, math.pi * 2)

    def update(self):
        self.y += self.speed
        self.twinkle_phase += 0.05
        if self.y > self.canvas_h:
            self.x = random.randint(0, self.canvas_w)
            self.y = 0
            self.size = random.uniform(0.5, 2.5)
            self.speed = random.uniform(0.2, 1.2)

    def get_color(self):
        b = int(self.brightness * (0.6 + 0.4 * math.sin(self.twinkle_phase)))
        return f"#{b:02x}{b:02x}{min(255, b + 30):02x}"


# ─────────────────────────────────────────────
#  Tấm ảnh có thể kéo thả
# ─────────────────────────────────────────────
class DraggablePhoto:
    def __init__(self, canvas, image_path, x, y, face_cascade):
        self.canvas = canvas
        self.image_path = image_path
        self.x = x
        self.y = y
        self.face_cascade = face_cascade
        self.dragging = False
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.selected = False
        self.glow_phase = random.uniform(0, math.pi * 2)
        self.hover = False

        # Tải và xử lý ảnh
        self.original_pil = Image.open(image_path).convert("RGB")
        self.thumbnail_size = (200, 200)
        self.pil_image = self.original_pil.copy()
        self.pil_image.thumbnail(self.thumbnail_size, Image.LANCZOS)

        # Nhận dạng khuôn mặt
        self.faces = self._detect_faces()
        self.face_count = len(self.faces)

        # Tạo ảnh hiển thị
        self.tk_image = None
        self.canvas_image_id = None
        self.canvas_border_id = None
        self.canvas_label_id = None
        self.canvas_face_ids = []
        self._render()

    def _detect_faces(self):
        """Nhận dạng khuôn mặt trong ảnh gốc rồi scale về thumbnail"""
        cv_img = cv2.cvtColor(np.array(self.original_pil), cv2.COLOR_RGB2GRAY)
        faces = self.face_cascade.detectMultiScale(
            cv_img, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
        )
        if len(faces) == 0:
            return []

        # Scale tọa độ về kích thước thumbnail
        orig_w, orig_h = self.original_pil.size
        thumb_w, thumb_h = self.pil_image.size
        scale_x = thumb_w / orig_w
        scale_y = thumb_h / orig_h

        scaled = []
        for (fx, fy, fw, fh) in faces:
            scaled.append((
                int(fx * scale_x), int(fy * scale_y),
                int(fw * scale_x), int(fh * scale_y)
            ))
        return scaled

    def _render(self):
        """Vẽ ảnh lên canvas với viền phát sáng"""
        w, h = self.pil_image.size

        # Viền phát sáng
        glow_color = "#00ffff" if self.selected else ("#7b68ee" if self.hover else "#1a1a4e")
        border = 3 if self.selected else 2

        if self.canvas_border_id:
            self.canvas.delete(self.canvas_border_id)
        self.canvas_border_id = self.canvas.create_rectangle(
            self.x - border - 2, self.y - border - 2,
            self.x + w + border + 2, self.y + h + border + 2,
            outline=glow_color, width=border, tags="photo_border"
        )

        # Ảnh chính
        self.tk_image = ImageTk.PhotoImage(self.pil_image)
        if self.canvas_image_id:
            self.canvas.delete(self.canvas_image_id)
        self.canvas_image_id = self.canvas.create_image(
            self.x, self.y, anchor="nw", image=self.tk_image, tags="photo"
        )

        # Nhãn số khuôn mặt
        label = f"👤 {self.face_count} khuôn mặt" if self.face_count > 0 else "Không có khuôn mặt"
        label_color = "#00ff88" if self.face_count > 0 else "#ff6666"
        if self.canvas_label_id:
            self.canvas.delete(self.canvas_label_id)
        self.canvas_label_id = self.canvas.create_text(
            self.x + w // 2, self.y + h + 12,
            text=label, fill=label_color,
            font=("Consolas", 9, "bold"), tags="photo_label"
        )

        # Vẽ khung khuôn mặt
        for fid in self.canvas_face_ids:
            self.canvas.delete(fid)
        self.canvas_face_ids = []
        for (fx, fy, fw, fh) in self.faces:
            fid = self.canvas.create_rectangle(
                self.x + fx, self.y + fy,
                self.x + fx + fw, self.y + fy + fh,
                outline="#00ff00", width=2, dash=(4, 2), tags="face_box"
            )
            self.canvas_face_ids.append(fid)

        # Đưa ảnh lên trên cùng
        self.canvas.tag_raise(self.canvas_image_id)
        self.canvas.tag_raise(self.canvas_label_id)
        for fid in self.canvas_face_ids:
            self.canvas.tag_raise(fid)

    def move_to(self, x, y):
        dx = x - self.x
        dy = y - self.y
        self.x = x
        self.y = y
        self.canvas.move(self.canvas_image_id, dx, dy)
        self.canvas.move(self.canvas_border_id, dx, dy)
        self.canvas.move(self.canvas_label_id, dx, dy)
        for fid in self.canvas_face_ids:
            self.canvas.move(fid, dx, dy)

    def contains(self, mx, my):
        w, h = self.pil_image.size
        return self.x <= mx <= self.x + w and self.y <= my <= self.y + h

    def delete(self):
        for item in [self.canvas_image_id, self.canvas_border_id, self.canvas_label_id]:
            if item:
                self.canvas.delete(item)
        for fid in self.canvas_face_ids:
            self.canvas.delete(fid)


# ─────────────────────────────────────────────
#  Ứng dụng chính
# ─────────────────────────────────────────────
class SpaceFaceGallery:
    def __init__(self, root):
        self.root = root
        self.root.title("🚀 Space Face Gallery — Nhận dạng khuôn mặt")
        self.root.configure(bg="#000010")
        self.root.geometry("1200x750")
        self.root.minsize(800, 600)

        # Tải bộ nhận dạng khuôn mặt
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

        self.photos: list[DraggablePhoto] = []
        self.selected_photo: DraggablePhoto | None = None
        self.drag_start_x = 0
        self.drag_start_y = 0

        self._build_ui()
        self._spawn_stars()
        self._animate()

    # ── Giao diện ──────────────────────────────
    def _build_ui(self):
        # Thanh công cụ trên cùng
        toolbar = tk.Frame(self.root, bg="#0a0a2e", height=50)
        toolbar.pack(fill="x", side="top")
        toolbar.pack_propagate(False)

        title_lbl = tk.Label(
            toolbar, text="🚀  SPACE FACE GALLERY",
            bg="#0a0a2e", fg="#00ffff",
            font=("Consolas", 16, "bold")
        )
        title_lbl.pack(side="left", padx=20)

        btn_style = dict(bg="#1a1a5e", fg="#00ffff", activebackground="#2a2a8e",
                         activeforeground="#ffffff", relief="flat",
                         font=("Consolas", 10, "bold"), padx=12, pady=6, cursor="hand2")

        tk.Button(toolbar, text="📂  Thêm ảnh", command=self._add_photos, **btn_style).pack(side="left", padx=5, pady=8)
        tk.Button(toolbar, text="🗑  Xóa ảnh đã chọn", command=self._delete_selected, **btn_style).pack(side="left", padx=5)
        tk.Button(toolbar, text="🔍  Nhận dạng lại", command=self._redetect_all, **btn_style).pack(side="left", padx=5)
        tk.Button(toolbar, text="🧹  Xóa tất cả", command=self._clear_all, **btn_style).pack(side="left", padx=5)

        # Nhãn thông tin góc phải
        self.info_var = tk.StringVar(value="Chưa có ảnh nào")
        tk.Label(toolbar, textvariable=self.info_var,
                 bg="#0a0a2e", fg="#aaaaff",
                 font=("Consolas", 9)).pack(side="right", padx=20)

        # Canvas chính
        self.canvas = tk.Canvas(
            self.root, bg="#000010",
            highlightthickness=0, cursor="crosshair"
        )
        self.canvas.pack(fill="both", expand=True)

        # Thanh trạng thái dưới
        self.status_var = tk.StringVar(value="💡 Kéo thả ảnh để di chuyển  |  Nhấp để chọn  |  Nhấn Delete để xóa")
        status_bar = tk.Label(
            self.root, textvariable=self.status_var,
            bg="#0a0a2e", fg="#556688",
            font=("Consolas", 9), anchor="w", padx=10
        )
        status_bar.pack(fill="x", side="bottom")

        # Sự kiện chuột
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Motion>", self._on_hover)
        self.root.bind("<Delete>", lambda e: self._delete_selected())
        self.root.bind("<Escape>", lambda e: self._deselect())

    # ── Ngôi sao nền ───────────────────────────
    def _spawn_stars(self):
        self.stars = []
        self.star_ids = []
        w = self.root.winfo_screenwidth()
        h = self.root.winfo_screenheight()
        for _ in range(200):
            self.stars.append(Star(w, h))

    # ── Vòng lặp animation ─────────────────────
    def _animate(self):
        self.canvas.delete("star")
        for star in self.stars:
            star.update()
            r = star.size
            self.canvas.create_oval(
                star.x - r, star.y - r, star.x + r, star.y + r,
                fill=star.get_color(), outline="", tags="star"
            )

        # Đưa ảnh lên trên ngôi sao
        self.canvas.tag_raise("photo_border")
        self.canvas.tag_raise("photo")
        self.canvas.tag_raise("photo_label")
        self.canvas.tag_raise("face_box")

        # Hiệu ứng glow nhấp nháy cho ảnh được chọn
        if self.selected_photo:
            phase = time.time() * 3
            intensity = int(128 + 127 * math.sin(phase))
            color = f"#{intensity:02x}{min(255,intensity+50):02x}ff"
            self.canvas.itemconfig(self.selected_photo.canvas_border_id, outline=color)

        self.root.after(30, self._animate)

    # ── Thêm ảnh ───────────────────────────────
    def _add_photos(self):
        paths = filedialog.askopenfilenames(
            title="Chọn ảnh",
            filetypes=[("Ảnh", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"), ("Tất cả", "*.*")]
        )
        if not paths:
            return

        self.status_var.set("⏳ Đang nhận dạng khuôn mặt…")
        self.root.update()

        cw = self.canvas.winfo_width() or 1000
        ch = self.canvas.winfo_height() or 600

        for path in paths:
            try:
                x = random.randint(50, max(51, cw - 260))
                y = random.randint(50, max(51, ch - 260))
                photo = DraggablePhoto(self.canvas, path, x, y, self.face_cascade)
                self.photos.append(photo)
            except Exception as e:
                messagebox.showerror("Lỗi", f"Không thể tải ảnh:\n{path}\n\n{e}")

        self._update_info()
        self.status_var.set(f"✅ Đã thêm {len(paths)} ảnh  |  Kéo thả để di chuyển")

    # ── Sự kiện chuột ──────────────────────────
    def _on_press(self, event):
        clicked = self._photo_at(event.x, event.y)
        if clicked:
            # Deselect cũ
            if self.selected_photo and self.selected_photo is not clicked:
                self.selected_photo.selected = False
                self.selected_photo._render()

            self.selected_photo = clicked
            clicked.selected = True
            clicked.dragging = True
            clicked.drag_offset_x = event.x - clicked.x
            clicked.drag_offset_y = event.y - clicked.y
            clicked._render()
            self.status_var.set(f"🖱 Đang kéo: {os.path.basename(clicked.image_path)}")
        else:
            self._deselect()

    def _on_drag(self, event):
        if self.selected_photo and self.selected_photo.dragging:
            new_x = event.x - self.selected_photo.drag_offset_x
            new_y = event.y - self.selected_photo.drag_offset_y
            self.selected_photo.move_to(new_x, new_y)

    def _on_release(self, event):
        if self.selected_photo:
            self.selected_photo.dragging = False
            self.status_var.set(f"📌 Đã đặt: {os.path.basename(self.selected_photo.image_path)}")

    def _on_hover(self, event):
        hovered = self._photo_at(event.x, event.y)
        for p in self.photos:
            was_hover = p.hover
            p.hover = (p is hovered and p is not self.selected_photo)
            if p.hover != was_hover:
                p._render()

    def _photo_at(self, x, y):
        """Trả về ảnh trên cùng tại tọa độ (x, y)"""
        for p in reversed(self.photos):
            if p.contains(x, y):
                return p
        return None

    # ── Xóa / Reset ────────────────────────────
    def _delete_selected(self):
        if not self.selected_photo:
            return
        self.selected_photo.delete()
        self.photos.remove(self.selected_photo)
        self.selected_photo = None
        self._update_info()
        self.status_var.set("🗑 Đã xóa ảnh")

    def _deselect(self):
        if self.selected_photo:
            self.selected_photo.selected = False
            self.selected_photo._render()
            self.selected_photo = None

    def _clear_all(self):
        if not self.photos:
            return
        if messagebox.askyesno("Xác nhận", "Xóa tất cả ảnh?"):
            for p in self.photos:
                p.delete()
            self.photos.clear()
            self.selected_photo = None
            self._update_info()
            self.status_var.set("🧹 Đã xóa tất cả ảnh")

    def _redetect_all(self):
        if not self.photos:
            return
        self.status_var.set("🔍 Đang nhận dạng lại…")
        self.root.update()
        for p in self.photos:
            p.faces = p._detect_faces()
            p.face_count = len(p.faces)
            p._render()
        self._update_info()
        self.status_var.set("✅ Nhận dạng lại hoàn tất")

    def _update_info(self):
        total_faces = sum(p.face_count for p in self.photos)
        self.info_var.set(f"🖼 {len(self.photos)} ảnh  |  👤 {total_faces} khuôn mặt")


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = SpaceFaceGallery(root)
    root.mainloop()
