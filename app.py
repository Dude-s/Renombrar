import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pypdf import PdfReader, PdfWriter


class RenombradorPDFApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Renombrador de PDFs")
        self.root.geometry("900x620")
        self.root.minsize(860, 560)

        self.archivos_seleccionados = []
        self.estado = tk.StringVar(value="Listo")

        # Busca este texto y toma el número que viene después
        self.patron_fijo = (
            r"Número\s+de\s+cuenta\s+con\s+beneficiario\s+de\s+factura\s*/\s*"
            r"Referencia\s+del\s+cliente\s*(\d+)"
        )
        self.cantidad_digitos = 4

        self._crear_interfaz()

    def _crear_interfaz(self):
        frame_botones = ttk.LabelFrame(self.root, text="Selección", padding=10)
        frame_botones.pack(fill="x", padx=10, pady=(10, 10))

        ttk.Button(frame_botones, text="Seleccionar PDF", command=self.seleccionar_un_pdf).pack(side="left", padx=5)
        ttk.Button(frame_botones, text="Seleccionar varios PDFs", command=self.seleccionar_varios_pdfs).pack(side="left", padx=5)
        ttk.Button(frame_botones, text="Seleccionar carpeta", command=self.seleccionar_carpeta).pack(side="left", padx=5)
        ttk.Button(frame_botones, text="Limpiar lista", command=self.limpiar_lista).pack(side="left", padx=5)

        frame_lista = ttk.LabelFrame(self.root, text="Archivos seleccionados", padding=10)
        frame_lista.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.lista = tk.Listbox(frame_lista, selectmode=tk.EXTENDED)
        self.lista.pack(fill="both", expand=True, side="left")

        scrollbar = ttk.Scrollbar(frame_lista, orient="vertical", command=self.lista.yview)
        scrollbar.pack(side="right", fill="y")
        self.lista.configure(yscrollcommand=scrollbar.set)

        frame_acciones = ttk.LabelFrame(self.root, text="Acciones", padding=10)
        frame_acciones.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Button(frame_acciones, text="Vista previa", command=self.vista_previa).pack(side="left", padx=5)
        ttk.Button(frame_acciones, text="Renombrar seleccionados", command=self.renombrar_todos).pack(side="left", padx=5)
        ttk.Button(frame_acciones, text="Separar PDF por páginas", command=self.separar_pdf_paginas).pack(side="left", padx=5)
        ttk.Button(frame_acciones, text="Separar y renombrar páginas", command=self.separar_y_renombrar).pack(side="left", padx=5)

        frame_log = ttk.LabelFrame(self.root, text="Resultado", padding=10)
        frame_log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.texto_log = tk.Text(frame_log, height=10)
        self.texto_log.pack(fill="both", expand=True)

        ttk.Label(self.root, textvariable=self.estado, relief="sunken", anchor="w").pack(fill="x", side="bottom")

    def log(self, mensaje):
        self.texto_log.insert("end", mensaje + "\n")
        self.texto_log.see("end")

    def actualizar_lista(self):
        self.lista.delete(0, "end")
        for archivo in self.archivos_seleccionados:
            self.lista.insert("end", archivo)
        self.estado.set(f"{len(self.archivos_seleccionados)} archivo(s) cargado(s)")

    def limpiar_lista(self):
        self.archivos_seleccionados = []
        self.actualizar_lista()
        self.log("Lista limpiada.")

    def seleccionar_un_pdf(self):
        archivo = filedialog.askopenfilename(
            title="Selecciona un PDF",
            filetypes=[("Archivos PDF", "*.pdf")]
        )
        if archivo:
            self.archivos_seleccionados = [archivo]
            self.actualizar_lista()
            self.log(f"PDF seleccionado: {archivo}")

    def seleccionar_varios_pdfs(self):
        archivos = filedialog.askopenfilenames(
            title="Selecciona uno o varios PDFs",
            filetypes=[("Archivos PDF", "*.pdf")]
        )
        if archivos:
            self.archivos_seleccionados = list(archivos)
            self.actualizar_lista()
            self.log(f"Se cargaron {len(archivos)} PDF(s).")

    def seleccionar_carpeta(self):
        carpeta = filedialog.askdirectory(title="Selecciona una carpeta")
        if carpeta:
            pdfs = [
                os.path.join(carpeta, f)
                for f in os.listdir(carpeta)
                if f.lower().endswith(".pdf")
            ]
            self.archivos_seleccionados = pdfs
            self.actualizar_lista()
            self.log(f"Carpeta seleccionada: {carpeta}")
            self.log(f"PDFs encontrados: {len(pdfs)}")

    def extraer_texto_pdf(self, ruta_pdf):
        try:
            reader = PdfReader(ruta_pdf)
            texto = []
            for pagina in reader.pages:
                texto.append(pagina.extract_text() or "")
            return "\n".join(texto)
        except Exception as e:
            self.log(f"[ERROR] No se pudo leer {ruta_pdf}: {e}")
            return ""

    def buscar_valor(self, texto):
        coincidencia = re.search(self.patron_fijo, texto, re.IGNORECASE)
        if not coincidencia:
            return None

        numero = coincidencia.group(1)
        if len(numero) < self.cantidad_digitos:
            return None

        return numero[-self.cantidad_digitos:]

    def construir_nombre(self, valor):
        return f"{valor}.pdf"

    def nombre_unico(self, carpeta, nombre_base):
        base, ext = os.path.splitext(nombre_base)
        destino = os.path.join(carpeta, nombre_base)
        contador = 1

        while os.path.exists(destino):
            destino = os.path.join(carpeta, f"{base}_{contador}{ext}")
            contador += 1

        return destino

    def vista_previa(self):
        if not self.archivos_seleccionados:
            messagebox.showwarning("Aviso", "Primero selecciona uno o más PDFs.")
            return

        self.log("=== VISTA PREVIA ===")
        for ruta in self.archivos_seleccionados:
            texto = self.extraer_texto_pdf(ruta)
            valor = self.buscar_valor(texto)

            if valor:
                nuevo = self.construir_nombre(valor)
                self.log(f"{os.path.basename(ruta)}  ->  {nuevo}")
            else:
                self.log(f"{os.path.basename(ruta)}  ->  [SIN COINCIDENCIA]")

    def renombrar_todos(self):
        if not self.archivos_seleccionados:
            messagebox.showwarning("Aviso", "Primero selecciona uno o más PDFs.")
            return

        ok = 0
        fail = 0
        nuevas_rutas = []

        for ruta in self.archivos_seleccionados:
            texto = self.extraer_texto_pdf(ruta)
            valor = self.buscar_valor(texto)

            if not valor:
                self.log(f"[AVISO] Sin coincidencia: {ruta}")
                fail += 1
                nuevas_rutas.append(ruta)
                continue

            carpeta = os.path.dirname(ruta)
            nuevo_nombre = self.construir_nombre(valor)
            nueva_ruta = self.nombre_unico(carpeta, nuevo_nombre)

            try:
                os.rename(ruta, nueva_ruta)
                self.log(f"[OK] {os.path.basename(ruta)} -> {os.path.basename(nueva_ruta)}")
                nuevas_rutas.append(nueva_ruta)
                ok += 1
            except Exception as e:
                self.log(f"[ERROR] No se pudo renombrar {ruta}: {e}")
                nuevas_rutas.append(ruta)
                fail += 1

        self.archivos_seleccionados = nuevas_rutas
        self.actualizar_lista()
        messagebox.showinfo("Proceso terminado", f"Renombrados: {ok}\nFallidos: {fail}")

    def separar_pdf_paginas(self):
        if len(self.archivos_seleccionados) != 1:
            messagebox.showwarning("Aviso", "Selecciona solo un PDF para separarlo por páginas.")
            return

        ruta = self.archivos_seleccionados[0]

        try:
            reader = PdfReader(ruta)
            nombre_base = os.path.splitext(os.path.basename(ruta))[0]
            carpeta = os.path.dirname(ruta)
            salida = os.path.join(carpeta, f"{nombre_base}_paginas")
            os.makedirs(salida, exist_ok=True)

            generados = []
            for i, pagina in enumerate(reader.pages, start=1):
                writer = PdfWriter()
                writer.add_page(pagina)
                archivo_salida = os.path.join(salida, f"{nombre_base}_pag_{i}.pdf")
                with open(archivo_salida, "wb") as f:
                    writer.write(f)
                generados.append(archivo_salida)

            self.archivos_seleccionados = generados
            self.actualizar_lista()
            self.log(f"[OK] PDF separado en {len(generados)} página(s).")
            messagebox.showinfo("Éxito", f"Se separó en {len(generados)} página(s).")

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo separar el PDF:\n{e}")

    def separar_y_renombrar(self):
        self.separar_pdf_paginas()
        if self.archivos_seleccionados:
            self.renombrar_todos()


if __name__ == "__main__":
    root = tk.Tk()
    app = RenombradorPDFApp(root)
    root.mainloop()