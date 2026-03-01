import customtkinter as ctk
import yt_dlp
import cv2
import os
import logging
import numpy as np
from moviepy import VideoFileClip, CompositeVideoClip, AudioFileClip
import moviepy.audio.fx as afx
from threading import Thread

# --- KONFIGURASI ENGINE ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
FFMPEG_PATH = os.path.join(CURRENT_DIR, "ffmpeg.exe")
os.environ["IMAGEIO_FFMPEG_EXE"] = FFMPEG_PATH
logging.getLogger("moviepy").setLevel(logging.ERROR)

face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

class ViralStudioFixed(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Viral Studio Pro - Ultra Lock Edition")
        self.geometry("850x850")
        ctk.set_appearance_mode("dark")

        # Variabel Stabilizer yang diperketat
        self.locked_x = 0.5
        self.is_locked = False

        # UI
        self.header = ctk.CTkLabel(self, text="🎬 PODCAST STABLE ENGINE", font=("Impact", 45), text_color="#00F2EA")
        self.header.pack(pady=20)
        self.text_area = ctk.CTkTextbox(self, width=700, height=180)
        self.text_area.insert("0.0", "# Paste link YouTube...\n")
        self.text_area.pack(pady=10)
        
        self.status_label = ctk.CTkLabel(self, text="Status: Ready", font=("Arial", 15, "bold"))
        self.status_label.pack(pady=10)
        self.progress_bar = ctk.CTkProgressBar(self, width=650)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10)

        self.start_btn = ctk.CTkButton(self, text="MULAI EKSEKUSI STABIL 🔥", command=self.start_thread, 
                                       fg_color="#FF0050", width=450, height=65, font=("Arial", 20, "bold"))
        self.start_btn.pack(pady=30)

    def log(self, message):
        print(f">>> {message}")
        self.status_label.configure(text=message)

    def start_thread(self):
        self.start_btn.configure(state="disabled")
        Thread(target=self.main_engine, daemon=True).start()

    def find_main_face(self, clip):
        """Mencari posisi wajah rata-rata di awal video untuk mengunci kamera"""
        self.log("Menganalisa posisi wajah pembicara...")
        frames_to_check = [clip.get_frame(t) for t in np.linspace(0, min(5, clip.duration), 10)]
        x_positions = []

        for frame in frames_to_check:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            if len(faces) > 0:
                (x, y, w, h) = faces[0]
                x_positions.append((x + w/2) / frame.shape[1])
        
        if x_positions:
            return sum(x_positions) / len(x_positions)
        return 0.5 # Default tengah jika wajah tidak ketemu

    def main_engine(self):
        lines = self.text_area.get("1.0", "end").split("\n")
        links = [l.strip() for l in lines if l.strip() and "http" in l]

        for i, url in enumerate(links):
            try:
                temp_video = f"temp_raw_{i}.mp4"
                output_name = f"PODCAST_STABLE_{i+1}.mp4"
                
                # 1. Download
                self.log(f"Downloading: {url}...")
                ydl_opts = {'outtmpl': temp_video, 'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]', 'quiet': True, 'ffmpeg_location': CURRENT_DIR}
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                # 2. Re-framing
                clip = VideoFileClip(temp_video).subclipped(10, 40)
                w, h = clip.size
                target_w = h * (9/16)
                
                # Cari posisi wajah yang paling stabil (Anchor)
                anchor_x_percent = self.find_main_face(clip)
                center_x = anchor_x_percent * w
                
                # Pastikan area crop tidak keluar dari frame asli (Penyebab video kotak-kotak)
                x1 = int(max(0, min(w - target_w, center_x - (target_w / 2))))
                x2 = int(x1 + target_w)

                self.log("Proses Crop Vertikal...")
                # Gunakan crop standar moviepy (lebih stabil daripada image_transform manual)
                final_clip = clip.cropped(x1=x1, y1=0, x2=x2, y2=h)

                # 3. Audio
                final_audio = clip.audio
                music_path = os.path.join(CURRENT_DIR, "bg_music.mp3")
                if os.path.exists(music_path):
                    bg_music = AudioFileClip(music_path).with_duration(clip.duration)
                    bg_music = afx.multiply_volume(bg_music, 0.1)
                    from moviepy import CompositeAudioClip
                    final_audio = CompositeAudioClip([clip.audio, bg_music])

                # 4. Render
                self.log(f"Rendering: {output_name}...")
                final_clip.with_audio(final_audio).write_videofile(output_name, codec="libx264", audio_codec="aac", fps=24, threads=4, logger=None)

                clip.close()
                if os.path.exists(temp_video): os.remove(temp_video)
                self.log(f"✅ Selesai: {output_name}")

            except Exception as e:
                self.log(f"Gagal: {str(e)}")

        self.start_btn.configure(state="normal")

if __name__ == "__main__":
    app = ViralStudioFixed()
    app.mainloop()