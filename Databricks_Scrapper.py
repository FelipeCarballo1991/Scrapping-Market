import sys
import os
import pandas as pd
from datetime import datetime
from playwright.sync_api import sync_playwright

FECHA = datetime.now().strftime("%d-%m-%Y")
FECHA_COMPLETA = datetime.now().strftime("%Y-%m-%d_%H:%M_%S")


URLS = {  
        "bife_americano": {
        "nombre": "Bife Americano",        
        "unidad": "1",        
        "categoria": "Carnes",
        "urls": {
                "Coto": "https://www.cotodigital.com.ar/sitios/cdigi/productos/bife-americano-x-kg/_/R-00041414-00041414-200?Dy=1",           
             
                }
 }
}


def obtener_precio(page, url):
    try:
        page.goto(url, timeout=60000)

        try:            
            page.wait_for_load_state("networkidle")  # ⏳ espera que todo se cargue
        except Exception as e:
            print("Falla Workidle")
            page.wait_for_load_state("load")      

        precio_raw = None
        selectores_posibles = [
            'var.price.h3.ng-star-inserted',
            'var.price.h3',
            'div.mb-1 var.price.h3',
            'div.mb-1 var',
            'price h3',
            "span.diaio-store-5-x-sellingPriceValue",
            'div.vtex-price-format-gallery',
            "span[class*='product-price-0-x-currencyContainer']"
        ]
        errores_precio = []  # lista para registrar errores por selector
        for selector in selectores_posibles:
            try:
                page.wait_for_selector(selector, timeout=10000)
                if "currencyContainer" in selector:
                    span_container = page.query_selector(selector)
                    span_elements = span_container.query_selector_all("span")
                    precio_raw = ''.join([s.inner_text().strip() for s in span_elements]).replace("\u00a0", "")
                else:
                    precio_raw = page.query_selector(selector).inner_text().strip()
                break
            except Exception as e:
                errores_precio.append(f"{selector} → {e.__class__.__name__}: {e}")
                continue

        if not precio_raw:
            print(f"[ERROR] No se encontró el precio en {url}\nDetalles:\n" + "\n".join(errores_precio))
            return  None

        precio = float(precio_raw.replace("$", "").replace(".", "").replace(",", "."))
        return precio

    except Exception as e:
        print(f"Error al scrapear {url}: {e}")
        return None, None


print("-----------------INICIO DE EJECUCION SCRAPPER MARKET----------------------")
print(f"⏳ EJECUCION DEL DIA: {FECHA}")
print(f"⏳ INICIO DE EJECUCION: {datetime.now().strftime('%H:%M:%S')}")
print("--------------------------------------------------------------------------")


resultados = []

HEADLESS = os.environ.get("HEADLESS", "true").lower() == "true"
    
with sync_playwright() as p:          

    browser = p.chromium.launch(headless=HEADLESS, args=[
    "--window-position=-32000,-32000",
    "--window-size=800,600",
    "--disable-infobars",
    "--no-sandbox",
    "--disable-gpu",
    "--disable-blink-features=AutomationControlled"
    ])

    context = browser.new_context(
    viewport={"width": 1280, "height": 800},
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    )

    
    page = context.new_page()
    page.evaluate("""() => {
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    }""")

    for clave, datos in URLS.items():
        print(f"🔍 Procesando {datos['nombre']}")
        for supermercado, url in datos["urls"].items():
            print(f"    - En Supermercado {supermercado}...")
            precio = obtener_precio(page, url)
            if precio:
                resultados.append([
                    FECHA, datos["nombre"], precio, datos["unidad"], supermercado, datos["categoria"], url
                ])
            else:
                print(f"[ERROR] No se pudo obtener el precio para: {datos['nombre']} | {url}")
    browser.close()


    print("--------------------------------------------------------------------------")
    print(f"⏳ FIN DE EJECUCION: {datetime.now().strftime('%H:%M:%S')}")