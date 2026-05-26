import yt_dlp
import os
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import sys

# Clase mejorada para capturar TODA la salida, incluyendo FFmpeg
class MyLogger:
    def __init__(self, text_widget):
        self.text_widget = text_widget

    def debug(self, msg):
        self.write_to_console(msg)

    def warning(self, msg):
        self.write_to_console(f"⚠️ {msg}")

    def error(self, msg):
        self.write_to_console(f"❌ {msg}")

    def write_to_console(self, msg):
        # Filtramos mensajes vacíos o muy repetitivos si lo deseas, 
        # pero para ver el progreso de muxing dejamos pasar casi todo
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.insert(tk.END, msg + "\n")
        self.text_widget.see(tk.END) # Auto-scroll al final
        self.text_widget.config(state=tk.DISABLED)

def convertir_a_segundos(tiempo_str):
    if not tiempo_str: return None
    try:
        partes = tiempo_str.split(':')
        partes.reverse()
        return sum(float(parte) * (60 ** i) for i, parte in enumerate(partes))
    except: return None

def descargar_video(url, formato, inicio, fin, boton_descarga, label_estado, barra_progreso, label_porcentaje, consola):
    def progreso_hook(d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate')
            descargado = d.get('downloaded_bytes', 0)
            if total:
                porcentaje = (descargado / total) * 100
                barra_progreso['value'] = porcentaje
                label_porcentaje.config(text=f"{porcentaje:.1f}%")
        elif d['status'] == 'finished':
            label_porcentaje.config(text="100% - Procesando con FFmpeg...")

    try:
        opciones = {
            'outtmpl': '%(title)s.%(ext)s',
            'verbose': True,  # Activamos verbose para capturar más detalles
            'progress_hooks': [progreso_hook],
            'logger': MyLogger(consola),
            # ESTA ES LA CLAVE: Forzamos a FFmpeg a mostrar progreso en la salida estándar
            'external_downloader_args': ['-stats', '-loglevel', 'info'], 
        }

        # Configuración de formatos
        if formato in ['mp4', 'mkv', 'webm']:
            opciones['format'] = f'bestvideo[ext={formato if formato!="mkv" else "mp4"}]+bestaudio/best'
            opciones['merge_output_format'] = formato
        else:
            opciones['format'] = 'bestaudio/best'
            opciones['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': formato,
                'preferredquality': '192',
            }]

        if inicio or fin:
            start_sec = convertir_a_segundos(inicio) or 0
            end_sec = convertir_a_segundos(fin) or float('inf')
            opciones['download_ranges'] = yt_dlp.utils.download_range_func(None, [(start_sec, end_sec)])
            opciones['force_keyframes_at_cuts'] = True

        with yt_dlp.YoutubeDL(opciones) as ydl:
            ydl.download([url])
        
        label_estado.config(text="✅ ¡Finalizado!", fg="green")
        messagebox.showinfo("Éxito", "Proceso completado.")
        
    except Exception as e:
        label_estado.config(text="❌ Error.", fg="red")
        messagebox.showerror("Error", str(e))
    finally:
        boton_descarga.config(state=tk.NORMAL)

def procesar_interfaz():
    url = entrada_url.get().strip()
    if not url: return
    
    consola_texto.config(state=tk.NORMAL)
    consola_texto.delete(1.0, tk.END)
    consola_texto.config(state=tk.DISABLED)
    
    boton_descarga.config(state=tk.DISABLED)
    threading.Thread(target=descargar_video, args=(url, combo_formato.get(), entrada_inicio.get(), entrada_fin.get(), boton_descarga, label_estado, barra_progreso, label_porcentaje, consola_texto)).start()

# --- GUI ---
ventana = tk.Tk()
ventana.title("YouTube Downloader - Engineering Edition")
ventana.geometry("500x700")

marco = tk.Frame(ventana, padx=20, pady=10)
marco.pack(fill=tk.BOTH, expand=True)

tk.Label(marco, text="URL del Video:").pack(anchor="w")
entrada_url = tk.Entry(marco, width=60)
entrada_url.pack(pady=5)

tk.Label(marco, text="Formato:").pack(anchor="w")
combo_formato = ttk.Combobox(marco, values=['mp4', 'mkv', 'mp3', 'wav'], state="readonly")
combo_formato.set('mp4')
combo_formato.pack(pady=5)

# Tiempos
f_t = tk.Frame(marco)
f_t.pack(pady=10)
tk.Label(f_t, text="Inicio (MM:SS):").grid(row=0, column=0)
entrada_inicio = tk.Entry(f_t, width=10)
entrada_inicio.grid(row=0, column=1, padx=5)
tk.Label(f_t, text="Fin:").grid(row=0, column=2)
entrada_fin = tk.Entry(f_t, width=10)
entrada_fin.grid(row=0, column=3)

boton_descarga = tk.Button(marco, text="Descargar y Procesar", bg="#28a745", fg="white", font=("Arial", 10, "bold"), command=procesar_interfaz)
boton_descarga.pack(fill=tk.X, pady=10)

barra_progreso = ttk.Progressbar(marco, orient='horizontal', mode='determinate')
barra_progreso.pack(fill=tk.X)
label_porcentaje = tk.Label(marco, text="0.0%")
label_porcentaje.pack()

label_estado = tk.Label(marco, text="Esperando...", fg="gray")
label_estado.pack()

# LA CONSOLA DONDE VERÁS EL MUXING
tk.Label(marco, text="Salida de FFmpeg / yt-dlp:", font=("Consolas", 9, "bold")).pack(anchor="w", pady=(10,0))
consola_texto = scrolledtext.ScrolledText(marco, height=15, bg="#1e1e1e", fg="#dcdcdc", font=("Consolas", 8))
consola_texto.pack(fill=tk.BOTH, expand=True, pady=5)

ventana.mainloop()