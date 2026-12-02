import ctypes, io, os, subprocess, sys, time, base64, threading
import numpy as np
from PIL import Image
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn

# ترجمة ملف C++ تلقائياً عند التشغيل (يدعم ويندوز ولينكس)
lib_name = "matrix_engine.dll" if os.name == "nt" else "matrix_engine.so"
if not os.path.exists(lib_name) or os.path.getmtime("matrix_engine.cpp") > os.path.getmtime(lib_name):
    print("Compiling C++ engine...")
    subprocess.run(["g++", "-O3", "-shared", "-fPIC", "matrix_engine.cpp", "-o", lib_name], check=True)

lib = ctypes.CDLL(os.path.abspath(lib_name))
u8_ptr = np.ctypeslib.ndpointer(dtype=np.uint8, flags="C_CONTIGUOUS")
lib.cpp_grayscale.argtypes  = [u8_ptr, u8_ptr, ctypes.c_int, ctypes.c_int]
lib.cpp_bw.argtypes         = [u8_ptr, u8_ptr, ctypes.c_int, ctypes.c_int, ctypes.c_int]
lib.cpp_brightness.argtypes = [u8_ptr, u8_ptr, ctypes.c_int, ctypes.c_int, ctypes.c_int]
lib.cpp_flip.argtypes       = [u8_ptr, u8_ptr, ctypes.c_int, ctypes.c_int]
lib.cpp_rotate90.argtypes   = [u8_ptr, u8_ptr, ctypes.c_int, ctypes.c_int]

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
def index():
    with open("matrix_engine.cpp", "r", encoding="utf-8") as f:
        cpp_src = f.read().replace("<", "&lt;").replace(">", "&gt;")
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()
    return html.replace("{{CPP_SOURCE}}", cpp_src)

def sample_4x4(arr, label):
    h, w, _ = arr.shape
    cy, cx = h // 2, w // 2
    sub = arr[max(0, cy-2):min(h, cy+2), max(0, cx-2):min(w, cx+2)]
    out = [f"[{label} - {h}x{w}]"]
    for row in sub:
        out.append("[ " + "  ".join(f"({p[0]:3d},{p[1]:3d},{p[2]:3d})" for p in row) + " ]")
    return "\n".join(out)

@app.post("/process")
async def process_image(
    file: UploadFile = File(...),
    op: str = Form(...),
    beta: int = Form(50),
    thresh: int = Form(127)
):
    raw = await file.read()
    pil_img = Image.open(io.BytesIO(raw)).convert("RGB")
    src = np.ascontiguousarray(np.array(pil_img), dtype=np.uint8)
    h, w, _ = src.shape

    dst = np.zeros((w, h, 3), dtype=np.uint8) if op == "rotate" else np.zeros((h, w, 3), dtype=np.uint8)

    t0 = time.perf_counter()
    if op == "grayscale":
        lib.cpp_grayscale(src, dst, w, h)
    elif op == "bw":
        lib.cpp_bw(src, dst, w, h, thresh)
    elif op == "brightness":
        lib.cpp_brightness(src, dst, w, h, beta)
    elif op == "flip":
        lib.cpp_flip(src, dst, w, h)
    elif op == "rotate":
        lib.cpp_rotate90(src, dst, w, h)
    cpp_ms = round((time.perf_counter() - t0) * 1000, 3)

    buf = io.BytesIO()
    Image.fromarray(dst).save(buf, format="PNG")
    b64_img = base64.b64encode(buf.getvalue()).decode("utf-8")

    return JSONResponse({
        "image": b64_img,
        "orig_dim": f"{h}×{w}",
        "out_dim": f"{dst.shape[0]}×{dst.shape[1]}",
        "pixels": f"{w*h:,}",
        "cpp_ms": cpp_ms,
        "matrix_text": sample_4x4(src, "BEFORE") + "\n\n" + sample_4x4(dst, "AFTER C++")
    })

if __name__ == "__main__":
    # إذا كان يعمل داخل Colab يفتح رابط عام تلقائياً، وعلى جهازك يفتح localhost:8000
    if "google.colab" in sys.modules:
        from pycloudflared import try_cloudflare
        threading.Thread(target=lambda: uvicorn.run(app, host="127.0.0.1", port=8000, log_level="error"), daemon=True).start()
        print("Public Link:", try_cloudflare(port=8000).tunnel)
        input("Press Enter to stop...")
    else:
        print("Open in browser: http://127.0.0.1:8000")
        uvicorn.run(app, host="127.0.0.1", port=8000)
