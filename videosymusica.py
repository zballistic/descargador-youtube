import streamlit as st
import yt_dlp
import os
import tempfile
from pathlib import Path

# Configurar la página de Streamlit
st.set_page_config(page_title="MediaDownloader Pro", page_icon="📥", layout="centered")

st.title("📥 Descargador de YouTube")
st.subheader("Cola de descargas múltiple: Agrega tus videos y guárdalos")

# --- INICIALIZAR LA MEMORIA CACHÉ (SESSION STATE) ---
if "cola_descargas" not in st.session_state:
    st.session_state.cola_descargas = []

# Input para pegar el enlace
url = st.text_input("Pega el enlace de YouTube aquí:", placeholder="https://www.youtube.com/watch?v=...")

# Selector de formato y calidad
opcion_calidad = st.selectbox(
    "Selecciona el formato y calidad para este enlace:",
    (
        "🎬 Video - Máxima Calidad (1080p+)", 
        "🎬 Video - Calidad Estándar (720p)", 
        "🎬 Video - Calidad Ligera (480p)",
        "🎵 Audio - Música limpia (MP3)"
    )
)

# Función hook para rastrear los MB en tiempo real
def progreso_descarga(d):
    if d['status'] == 'downloading':
        descargado_bytes = d.get('downloaded_bytes', 0)
        total_bytes = d.get('total_bytes', 0) or d.get('total_bytes_estimate', 0)
        descargado_mb = descargado_bytes / (1024 * 1024)
        total_mb = total_bytes / (1024 * 1024)
        
        if total_mb > 0:
            porcentaje = (descargado_bytes / total_bytes) * 100
            texto_progreso.text(f"⏳ Procesando: {descargado_mb:.2f} MB de {total_mb:.2f} MB ({porcentaje:.1f}%)")
        else:
            texto_progreso.text(f"⏳ Procesando: {descargado_mb:.2f} MB descargados...")

# --- BOTÓN PARA AGREGAR A LA COLA ---
if st.button("➕ Agregar a la cola de descargas", use_container_width=True):
    if url:
        # Contenedores visuales para el proceso actual
        texto_progreso = st.empty()
        
        try:
            with st.spinner("Analizando y procesando enlace..."):
                # 1. Obtener info básica
                with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
                    info = ydl.extract_info(url, download=False)
                    titulo = info.get('title', 'Video de YouTube')
                
                # 2. Configurar rutas y formatos
                dir_temporal = tempfile.gettempdir()
                id_unico = len(st.session_state.cola_descargas)
                
                if "🎵 Audio" in opcion_calidad:
                    ext_final = "mp3"
                    mime_tipo = "audio/mp3"
                    path_salida = os.path.join(dir_temporal, f"audio_temp_{id_unico}.mp3")
                    
                    ydl_opts = {
                        'format': 'bestaudio/best',
                        'outtmpl': os.path.join(dir_temporal, f'audio_temp_{id_unico}.%(ext)s'),
                        'progress_hooks': [progreso_descarga],
                        'postprocessors': [{
                            'key': 'FFmpegExtractAudio',
                            'preferredcodec': 'mp3',
                            'preferredquality': '192',
                        }],
                    }
                else:
                    ext_final = "mp4"
                    mime_tipo = "video/mp4"
                    path_salida = os.path.join(dir_temporal, f"video_temp_{id_unico}.mp4")
                    
                    if "1080p+" in opcion_calidad:
                        formato_res = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
                    elif "720p" in opcion_calidad:
                        formato_res = 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best'
                    else:
                        formato_res = 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best'
                        
                    ydl_opts = {
                        'format': formato_res,
                        'outtmpl': path_salida,
                        'progress_hooks': [progreso_descarga],
                    }

                # 3. Descargar al almacenamiento temporal
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                
                # 4. Guardar los datos en la memoria de la sesión
                st.session_state.cola_descargas.append({
                    "titulo": titulo,
                    "archivo_path": path_salida,
                    "nombre_descarga": f"{titulo}.{ext_final}",
                    "mime": mime_tipo
                })
                
                texto_progreso.empty()
                st.toast(f"¡{titulo} agregado con éxito!", icon="✅")
                
        except Exception as e:
            st.error("Error al procesar el enlace. Asegúrate de que sea un video público válido.")
    else:
        st.warning("Por favor, pega un enlace primero.")

# --- RENDERIZAR LA COLA DE DESCARGAS (LA PILA) ---
if st.session_state.cola_descargas:
    st.write("---")
    st.subheader("📋 Archivos:")
    
    # Mostrar la pila en orden inverso (el más nuevo arriba) o normal
    for elemento in st.session_state.cola_descargas:
        with st.container():
            col_info, col_btn = st.columns([3, 1])
# --- RENDERIZAR LA COLA DE DESCARGAS (LA PILA) ---
if st.session_state.cola_descargas:
    st.write("---")
    st.subheader("📋 Tus archivos listos para descargar:")
    
    for elemento in st.session_state.cola_descargas:
        with st.container():
            col_info, col_btn = st.columns([3, 1])
            
            with col_info:
                icono = "🎵" if elemento["mime"] == "audio/mp3" else "🎬"
                st.write(f"{icono} **{elemento['titulo']}**")
                st.caption(f"Tipo: {elemento['mime'].split('/')[-1].upper()}")
            
            with col_btn:
                if os.path.exists(elemento["archivo_path"]):
                    with open(elemento["archivo_path"], "rb") as file:
                        st.download_button(
                            label="💾 Guardar",
                            data=file,
                            file_name=elemento["nombre_descarga"],
                            mime=elemento["mime"],
                            key=elemento["archivo_path"], 
                            use_container_width=True
                        )
            st.write("---")
            
    # Botón para limpiar toda la lista de un jalón
    if st.button("🗑️ Limpiar lista de descargas", use_container_width=True, type="secondary"):
        for elemento in st.session_state.cola_descargas:
            if os.path.exists(elemento["archivo_path"]):
                os.remove(elemento["archivo_path"])
        st.session_state.cola_descargas = []
        st.rerun()