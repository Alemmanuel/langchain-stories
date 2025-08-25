import streamlit as st
import requests
import time

# Configuración de la página
st.set_page_config(
    page_title="Chat con HuggingFace",
    page_icon="🤖",
    layout="centered"
)

# URL del backend
BACKEND_URL = "http://localhost:8000"

def check_backend_status():
    """Verificar si el backend está funcionando"""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return data.get("status") == "ok", data.get("message", "")
        return False, f"Error HTTP: {response.status_code}"
    except requests.exceptions.ConnectionError:
        return False, "No se puede conectar al backend. ¿Está ejecutándose en el puerto 8000?"
    except requests.exceptions.Timeout:
        return False, "Timeout al conectar con el backend"
    except Exception as e:
        return False, f"Error inesperado: {str(e)}"

def send_message(message):
    """Enviar mensaje al backend"""
    try:
        response = requests.post(
            f"{BACKEND_URL}/chat",
            json={"message": message},
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            return True, response.json()["response"]
        else:
            try:
                error_detail = response.json().get("detail", "Error desconocido")
            except:
                error_detail = response.text
            return False, f"Error {response.status_code}: {error_detail}"
            
    except requests.exceptions.ConnectionError:
        return False, "Error de conexión con el backend"
    except requests.exceptions.Timeout:
        return False, "Timeout - El modelo está tardando mucho en responder"
    except Exception as e:
        return False, f"Error inesperado: {str(e)}"

# Interfaz principal
st.title("🤖 Chat con HuggingFace")
st.markdown("Chatea con modelos de HuggingFace usando LangChain")

# Verificar estado del backend
with st.spinner("Verificando conexión con el backend..."):
    backend_ok, backend_message = check_backend_status()

if backend_ok:
    st.success(f"✅ Backend conectado: {backend_message}")
else:
    st.error(f"❌ Problema con el backend: {backend_message}")
    st.info("**Instrucciones:**\n1. Asegúrate de que el backend esté ejecutándose: `python backend.py`\n2. Verifica que esté en el puerto 8000\n3. Configura tu token de HuggingFace: `export HUGGINGFACEHUB_API_TOKEN=tu_token`")
    st.stop()

# Inicializar historial de chat
if "messages" not in st.session_state:
    st.session_state.messages = []

# Mostrar historial de mensajes
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input del usuario
if prompt := st.chat_input("Escribe tu mensaje aquí..."):
    if not prompt.strip():
        st.error("Por favor escribe un mensaje válido")
    else:
        # Agregar mensaje del usuario al historial
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generar respuesta del asistente
        with st.chat_message("assistant"):
            with st.spinner("Generando respuesta..."):
                success, response = send_message(prompt.strip())
                
                if success:
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                else:
                    st.error(f"Error: {response}")

# Sidebar con información
with st.sidebar:
    st.header("ℹ️ Información")
    st.markdown("""
    **Cómo usar:**
    1. Escribe tu mensaje en el chat
    2. Presiona Enter o haz clic en enviar
    3. Espera la respuesta del modelo
    
    **Configuración:**
    - Backend: FastAPI + LangChain
    - Modelos: HuggingFace (DialoGPT, FLAN-T5, etc.)
    - Puerto: 8000
    """)
    
    if st.button("🔄 Verificar Backend"):
        backend_ok, backend_message = check_backend_status()
        if backend_ok:
            st.success(backend_message)
        else:
            st.error(backend_message)
    
    if st.button("🗑️ Limpiar Chat"):
        st.session_state.messages = []
        st.rerun()
