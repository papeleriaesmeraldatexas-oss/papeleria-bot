from flask import Flask, request
import requests
import fitz  # PDF
from PIL import Image
from io import BytesIO
import docx
import tempfile

app = Flask(__name__)

# -------------------------
# CALCULAR TINTA
# -------------------------
def calcular_tinta(img):
    img = img.convert("L")
    pixeles = list(img.getdata())
    oscuros = sum(1 for p in pixeles if p < 200)
    return (oscuros / len(pixeles)) * 100


# -------------------------
# PROCESAR IMAGEN
# -------------------------
def procesar_imagen(archivo):
    img = Image.open(BytesIO(archivo))
    tinta = calcular_tinta(img)
    return 1, tinta


# -------------------------
# PROCESAR PDF
# -------------------------
def procesar_pdf(archivo):
    doc = fitz.open(stream=archivo, filetype="pdf")
    paginas = len(doc)

    total_tinta = 0
    for page in doc:
        pix = page.get_pixmap()
        img = Image.open(BytesIO(pix.tobytes()))
        total_tinta += calcular_tinta(img)

    return paginas, total_tinta / paginas


# -------------------------
# PROCESAR WORD
# -------------------------
def procesar_docx(archivo):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        tmp.write(archivo)
        ruta = tmp.name

    doc = docx.Document(ruta)

    texto = ""
    for p in doc.paragraphs:
        texto += p.text

    caracteres = len(texto)
    paginas = max(1, caracteres // 1800)

    tinta = 10  # estimación baja

    return paginas, tinta


# -------------------------
# PRECIOS B/N
# -------------------------
def precio_bn(paginas, tinta):
    if paginas > 300:
        return paginas * 0.70
    elif paginas > 100:
        return paginas * 0.80
    else:
        return paginas * 2 if tinta <= 50 else paginas * 3


# -------------------------
# COLOR ECONÓMICO
# -------------------------
def precio_color_economico(paginas, tinta, es_pdf=True):
    # DESCUENTOS CUADERNILLOS
    if es_pdf:
        if paginas > 200:
            return paginas * 1
        elif paginas > 100:
            return paginas * 1.5
        elif paginas > 50:
            return paginas * 2

    # TABLA NORMAL
    if tinta <= 30:
        return paginas * 3
    elif tinta <= 50:
        return paginas * 4
    elif tinta <= 70:
        return paginas * 5
    elif tinta <= 80:
        return paginas * 6
    elif tinta <= 90:
        return paginas * 7
    else:
        return paginas * 8


# -------------------------
# COLOR PREMIUM
# -------------------------
def precio_color_premium(paginas, tinta):
    if tinta <= 20:
        return paginas * 3
    elif tinta <= 30:
        return paginas * 5
    elif tinta <= 40:
        return paginas * 6
    elif tinta <= 50:
        return paginas * 8
    elif tinta <= 60:
        return paginas * 10
    elif tinta <= 70:
        return paginas * 12
    elif tinta <= 80:
        return paginas * 13
    elif tinta <= 90:
        return paginas * 14
    else:
        return paginas * 15


# -------------------------
# WEBHOOK
# -------------------------
@app.route("/webhook", methods=["POST"])
def webhook():
    media_url = request.form.get("MediaUrl0")
    media_type = request.form.get("MediaContentType0")

    if media_url:
        archivo = requests.get(media_url).content

        if "pdf" in media_type:
            paginas, tinta = procesar_pdf(archivo)
            es_pdf = True

        elif "image" in media_type:
            paginas, tinta = procesar_imagen(archivo)
            es_pdf = False

        elif "word" in media_type or "officedocument" in media_type:
            paginas, tinta = procesar_docx(archivo)
            es_pdf = False

        else:
            return "Formato no compatible. Usa PDF, imagen o Word 😊"

        # CALCULAR PRECIOS
        bn = precio_bn(paginas, tinta)
        eco = precio_color_economico(paginas, tinta, es_pdf)
        premium = precio_color_premium(paginas, tinta)

        respuesta = f"""📄 {paginas} hojas

🖤 Blanco y negro: ${bn:.2f}
🎨 Color económico: ${eco:.2f}
✨ Color premium: ${premium:.2f}

¿Cómo deseas tu impresión? 😊

💡 Nota: Papel especial o tamaños diferentes se cotizan aparte."""

    else:
        respuesta = "Envíame tu archivo para cotizar 😊"

    return respuesta


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)