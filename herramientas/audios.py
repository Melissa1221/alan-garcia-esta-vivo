"""Recorta de YouTube los audios de los poderes (menos de 5 s cada uno) y los guarda en audios/.

Uso: python herramientas/audios.py [carpeta_con_wav]
Necesita yt-dlp y ffmpeg. Con una carpeta usa los <id>.wav que ya esten ahi en vez de descargar.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

# poder: (id del video, desde, hasta)
CORTES = {
    "tu_gaaa": ("vCZW3UF5-nU", 5.33, 6.6),
    "tu_combi": ("I3lN1usEi80", 46.9, 49.3),
    "tu_llanta": ("qdbDtUuFE5Q", 4.92, 6.3),
    "tu_yape": ("YYVr23H9tsk", 0.2, 0.9),
    "tu_bebito": ("uKnVlPTnGIY", 10.65, 13.75),
    "tu_novayan": ("3hyGuubP7nk", 2.6, 4.0),
    "alan_caballo": ("kwHERGnxc2w", 66.3, 70.5),
    "alan_patada": ("hTe9c-2uCnM", 3.2, 5.0),
    "alan_imbeciles": ("162pnXvUMIE", 1.62, 3.48),
    "alan_plata": ("QOB4ndCCsMc", 48.4, 49.95),
    "alan_reggaeton": ("f01yVgKK7ec", 17.5, 21.3),
}

if __name__ == "__main__":
    salida = Path(__file__).parent.parent / "audios"
    salida.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporal:
        origen = Path(sys.argv[1] if len(sys.argv) > 1 else temporal)
        for nombre, (video, desde, hasta) in CORTES.items():
            wav = origen / f"{video}.wav"
            if not wav.exists():
                subprocess.run(["yt-dlp", "-q", "-x", "--audio-format", "wav", "-o", str(origen / "%(id)s.%(ext)s"), "--", video], check=True)
            dura = hasta - desde
            filtro = f"loudnorm=I=-14:TP=-1.5,afade=t=in:d=0.02,afade=t=out:st={dura - 0.12:.2f}:d=0.12"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(desde), "-t", str(dura), "-i", str(wav), "-af", filtro,
                            "-ac", "1", "-ar", "22050", "-c:a", "libvorbis", "-q:a", "4", str(salida / f"{nombre}.ogg")], check=True)
            print(f"{nombre}: {dura:.1f} s")
