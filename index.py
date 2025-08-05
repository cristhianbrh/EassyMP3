import os
import shutil
import threading
from tkinter import Tk, Label, Button, filedialog, StringVar, ttk
import ffmpeg

# Antes de usar ffmpeg, configura la variable de entorno
ffmpeg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ffmpeg', 'bin', 'ffmpeg.exe')
os.environ['PATH'] = os.path.dirname(ffmpeg_path) + os.pathsep + os.environ['PATH']

# --- Variables de control para cancelar ---
cancelar_var = threading.Event()

def convertir_m4a_a_mp3(input_folder, output_folder, progreso_var, cancion_var, progress_bar, cancion_bar, total_var, actual_var, root):
    archivos = []
    for dirpath, _, files in os.walk(input_folder):
        for file in files:
            archivos.append(os.path.join(dirpath, file))

    total = len(archivos)
    def set_var_safe(var, value):
        root.after(0, var.set, value)
    def set_bar_safe(bar, value):
        root.after(0, bar.__setitem__, 'value', value)

    set_var_safe(total_var, f"Total archivos: {total}")
    set_var_safe(actual_var, f"Actual: 0")
    contador = 0

    for ruta_archivo in archivos:
        if cancelar_var.is_set():
            set_var_safe(cancion_var, "Conversión cancelada.")
            set_var_safe(progreso_var, "Cancelado")
            set_bar_safe(progress_bar, 0)
            set_bar_safe(cancion_bar, 0)
            set_var_safe(peso_var, "Peso: -")
            set_var_safe(duracion_var, "Duración: -")
            return
        contador += 1
        set_var_safe(actual_var, f"Actual: {contador}")
        rel_path = os.path.relpath(ruta_archivo, input_folder)
        ruta_salida = os.path.join(output_folder, os.path.splitext(rel_path)[0] + ".mp3")
        ruta_salida_dir = os.path.dirname(ruta_salida)
        os.makedirs(ruta_salida_dir, exist_ok=True)

        nombre = os.path.basename(ruta_archivo)
        extension = os.path.splitext(nombre)[1].lower()
        set_var_safe(cancion_var, f"Procesando: {nombre}")
        set_bar_safe(cancion_bar, 0)  # Reiniciar barra de canción

        # Obtener peso y duración
        try:
            peso_bytes = os.path.getsize(ruta_archivo)
            peso_mb = peso_bytes / (1024 * 1024)
            set_var_safe(peso_var, f"Peso: {peso_mb:.2f} MB")
        except Exception:
            set_var_safe(peso_var, "Peso: -")

        duracion = "-"
        if extension == ".m4a":
            try:
                info = ffmpeg.probe(ruta_archivo)
                duracion_seg = float(info['format']['duration'])
                minutos = int(duracion_seg // 60)
                segundos = int(duracion_seg % 60)
                duracion = f"{minutos:02d}:{segundos:02d}"
                set_var_safe(duracion_var, f"Duración: {duracion}")
            except Exception:
                set_var_safe(duracion_var, "Duración: -")
        else:
            set_var_safe(duracion_var, "Duración: -")

        try:
            if extension == ".m4a":
                ffmpeg.input(ruta_archivo).output(ruta_salida, format='mp3', acodec='libmp3lame').run(overwrite_output=True, quiet=True)
                set_bar_safe(cancion_bar, 100)
            else:
                shutil.copy2(ruta_archivo, os.path.join(output_folder, rel_path))
                set_bar_safe(cancion_bar, 100)
        except Exception as e:
            print(f"Error al procesar {nombre}: {e}")
            set_bar_safe(cancion_bar, 0)

        progreso = int((contador / total) * 100)
        set_var_safe(progreso_var, f"{progreso}%")
        set_bar_safe(progress_bar, progreso)

    set_var_safe(cancion_var, "Conversión finalizada.")
    set_var_safe(progreso_var, "100%")
    set_bar_safe(progress_bar, 100)
    set_bar_safe(cancion_bar, 100)
    set_var_safe(peso_var, "Peso: -")
    set_var_safe(duracion_var, "Duración: -")

def seleccionar_carpeta_input():
    carpeta = filedialog.askdirectory()
    if carpeta:
        input_var.set(carpeta)

def seleccionar_carpeta_output():
    carpeta = filedialog.askdirectory()
    if carpeta:
        output_var.set(carpeta)

def iniciar_conversion():
    cancelar_var.clear()
    input_folder = input_var.get()
    output_folder = output_var.get()

    if not input_folder or not output_folder:
        cancion_var.set("Por favor, selecciona carpetas válidas.")
        return

    thread = threading.Thread(target=convertir_m4a_a_mp3, args=(input_folder, output_folder, progreso_var, cancion_var, progress_bar, cancion_bar, total_var, actual_var, root))
    thread.start()

def cancelar_conversion():
    cancelar_var.set()

# --- Interfaz ---
root = Tk()
root.title("Convertidor M4A a MP3")
root.geometry("540x480")

input_var = StringVar()
output_var = StringVar()
progreso_var = StringVar(value="0%")
cancion_var = StringVar(value="Esperando inicio...")
total_var = StringVar(value="Total archivos: 0")
actual_var = StringVar(value="Actual: 0")
peso_var = StringVar(value="Peso: -")
duracion_var = StringVar(value="Duración: -")

Label(root, text="Carpeta de entrada:").pack(pady=5)
Button(root, text="Seleccionar carpeta de entrada", command=seleccionar_carpeta_input).pack()
Label(root, textvariable=input_var, wraplength=500).pack()

Label(root, text="Carpeta de salida:").pack(pady=5)
Button(root, text="Seleccionar carpeta de salida", command=seleccionar_carpeta_output).pack()
Label(root, textvariable=output_var, wraplength=500).pack()

Label(root, textvariable=total_var).pack()
Label(root, textvariable=actual_var).pack()

Label(root, text="Progreso total:").pack(pady=10)
progress_bar = ttk.Progressbar(root, length=500, mode='determinate')
progress_bar.pack()
Label(root, textvariable=progreso_var).pack()

Label(root, text="Progreso de la canción actual:").pack(pady=10)
cancion_bar = ttk.Progressbar(root, length=500, mode='determinate')
cancion_bar.pack()

Label(root, textvariable=cancion_var, wraplength=500).pack(pady=5)
Label(root, textvariable=peso_var).pack()
Label(root, textvariable=duracion_var).pack()

Button(root, text="Iniciar conversión", command=iniciar_conversion).pack(pady=10)
Button(root, text="Cancelar conversión", command=cancelar_conversion).pack(pady=5)

root.mainloop()
