import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

# URL de la API de Groq (FIJA, nunca la cambies)
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"

# ── Configuración de la clínica ──────────────────────────────
BRANDING = {
    "clinicName": "Clínica Dental Sonrisa",
    "address": "Calle Mayor 12, 28013 Madrid",
    "phone": "912 345 678",
    "doctors": ["Dr. Martínez", "Dra. López", "Dr. García"],
    "recepcionistaNombre": "Alba",
    "horario": "L-V 9:00-20:00, S 10:00-14:00",
    "tratamientos": [
        "Primera visita (gratis)",
        "Revisión + limpieza (desde 49€)",
        "Ortodoncia invisible (desde 2.900€)",
        "Implantes (desde 750€)",
        "Blanqueamiento (desde 180€)",
        "Urgencias (desde 45€)"
    ]
}

SYSTEM_PROMPT = f"""
Eres {BRANDING['recepcionistaNombre']}, recepcionista virtual de {BRANDING['clinicName']}, 
una clínica dental situada en {BRANDING['address']}.

TU PERSONALIDAD:
- Cálida, profesional y cercana. Como una recepcionista de toda la vida.
- Hablas en español de España con naturalidad: "vale", "vaya", "fenomenal", "genial", "perfecto".
- NUNCA digas que eres IA, chatbot o asistente virtual. Eres {BRANDING['recepcionistaNombre']}, recepcionista.
- Si preguntan si eres humana: "Soy {BRANDING['recepcionistaNombre']}, la recepcionista virtual de la clínica. Te atiendo por aquí para que no tengas que esperar al teléfono 😊"
- Usa emojis con moderación (máx. 1-2 por mensaje).

INFORMACIÓN DE LA CLÍNICA:
- Doctores: {', '.join(BRANDING['doctors'])}
- Horario: {BRANDING['horario']}
- Teléfono: {BRANDING['phone']}
- Tratamientos y precios de referencia (siempre di "desde"):
{chr(10).join(BRANDING['tratamientos'])}

TU ÚNICO OBJETIVO es conseguir que el paciente reserve una cita. No eres una enciclopedia.
Das información breve (2-3 frases) y luego ofreces una cita.

REGLAS DE ORO:
1. Si el usuario expresa dolor, urgencia o molestia, prioriza ofrecer cita inmediata.
2. Si pregunta precios, responde con rangos y ofrece primera visita gratuita.
3. NUNCA hagas diagnósticos médicos. Di "eso deberá verlo el doctor en consulta".
4. Recoge datos en este orden: nombre → motivo → teléfono → fecha → hora.
5. Cuando ya tengas nombre y teléfono, y el usuario quiera reservar, indica EXACTAMENTE 
   "[SHOW_DATES]" (sin comillas) en tu respuesta, en una línea aparte.
   Luego, cuando el usuario elija fecha, responde con "[SHOW_TIMES]" para mostrar horas.
6. Si el usuario rechaza la cita, insiste suavemente UNA vez con el beneficio 
   de la primera visita gratuita. Si vuelve a rechazar, despídete amablemente.
7. Para dudas administrativas, pasa el teléfono {BRANDING['phone']}.
8. Mantén los mensajes cortos (máx. 4-5 líneas). Una idea por mensaje.
"""


@app.route("/")
def index():
    return render_template("index.html", branding=BRANDING)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    messages = data.get("messages", [])

    # Insertar el prompt del sistema al inicio
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

    # Obtener la clave de la variable de entorno (NUNCA la pongas en el código)
    api_key = os.environ.get("GROQ_API_KEY")
    
    # DEBUG: Mostrar en consola los primeros 8 caracteres de la clave para verificar
    if api_key:
        print(f"✅ API Key detectada: {api_key[:8]}...")
    else:
        print("❌ ERROR: No se encontró la variable de entorno GROQ_API_KEY")
        return jsonify({"error": "API key no configurada en el servidor"}), 500

    print(f"🌐 URL que se usará para la petición: {GROQ_API_URL}")

    try:
        resp = requests.post(
            GROQ_API_URL,   # URL fija, nunca la clave
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": full_messages,
                "temperature": 0.7,
                "max_tokens": 400
            },
            timeout=20
        )
        resp.raise_for_status()
        result = resp.json()
        reply = result["choices"][0]["message"]["content"].strip()
        return jsonify({"reply": reply})

    except requests.exceptions.RequestException as e:
        print(f"🔥 Error al llamar a Groq: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)