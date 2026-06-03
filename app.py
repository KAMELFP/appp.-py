import streamlit as stimport datetimeimport pandas as pdimport ioimport jsonimport gspreadfrom oauth2client.service_account import ServiceAccountCredentials
# =====================================================================# 🧠 CAPA 1: MOTOR ESTADÍSTICO INTERNO (LotoMetrikaCore)# =====================================================================class LotoMetrikaCore:
    def __init__(self):
        # Base de datos histórica inyectada directamente para evitar archivos externos rotos
        self.csv_data = """fecha,loteria,turno,primero,segundo,tercero,sumatoria,paridad_codigo
2025-12-01,NACIONAL,TARDE,12,45,88,145,P-I-P
2025-12-01,NACIONAL,NOCHE,3,67,91,161,I-O-I
2025-12-01,REAL,TARDE,22,34,56,112,P-P-P
2025-12-01,LOTEKA,NOCHE,15,28,73,116,I-P-O
2025-12-02,NACIONAL,TARDE,9,55,82,146,O-O-P
2025-12-02,NACIONAL,NOCHE,41,19,63,123,O-O-O
2025-12-02,REAL,TARDE,77,30,14,121,O-P-P
2025-12-02,LOTEKA,NOCHE,5,92,48,145,O-P-P
2025-12-03,NACIONAL,TARDE,33,66,11,110,O-P-O
2025-12-03,NACIONAL,NOCHE,24,89,7,120,P-O-O
2025-12-03,REAL,TARDE,50,18,95,163,P-O-O
2025-12-03,LOTEKA,NOCHE,44,21,69,134,P-O-O
2025-12-04,NACIONAL,TARDE,17,83,29,129,O-O-O
2025-12-04,NACIONAL,NOCHE,60,35,12,107,P-O-O
2025-12-04,REAL,TARDE,91,44,78,213,O-P-P
2025-12-04,LOTEKA,NOCHE,2,55,33,90,P-O-O
2025-12-05,NACIONAL,TARDE,28,74,16,118,P-P-P
2025-12-05,NACIONAL,NOCHE,53,9,81,143,O-O-O
2025-12-05,REAL,TARDE,10,62,45,117,P-P-O
2025-12-05,LOTEKA,NOCHE,76,31,4,111,P-O-O
2025-12-06,NACIONAL,TARDE,39,58,22,119,O-P-P
2025-12-06,NACIONAL,NOCHE,14,87,65,166,P-O-O
2025-12-06,REAL,TARDE,25,93,17,135,P-O-O
2025-12-06,LOTEKA,NOCHE,42,8,59,109,P-O-O
2026-01-01,NACIONAL,TARDE,11,44,77,132,O-P-P
2026-01-01,NACIONAL,NOCHE,36,92,25,153,P-O-O
2026-01-01,REAL,TARDE,54,19,68,141,P-O-O
2026-01-01,LOTEKA,NOCHE,7,83,46,136,O-O-P
2026-01-15,NACIONAL,TARDE,23,65,39,127,O-O-O
2026-01-15,NACIONAL,NOCHE,48,12,91,151,P-P-O
2026-01-15,REAL,TARDE,70,33,56,159,P-O-P
2026-01-15,LOTEKA,NOCHE,15,88,24,127,O-P-P
2026-02-10,NACIONAL,TARDE,5,79,42,126,O-O-P
2026-02-10,NACIONAL,NOCHE,31,64,18,113,O-P-P
2026-02-10,REAL,TARDE,99,27,53,179,O-O-O
2026-02-10,LOTEKA,NOCHE,40,16,85,141,P-P-P
2026-03-20,NACIONAL,TARDE,13,56,90,159,O-P-P"""
        self.df = pd.read_csv(io.StringIO(self.csv_data), parse_dates=['fecha'])
   
    def get_frequencies(self, loteria, turno, top_n=5):
        filtered_df = self.df[(self.df['loteria'] == loteria) & (self.df['turno'] == turno)]
        if filtered_df.empty:
            return [12, 24, 38], [5, 17, 45]
       
        all_numbers = pd.concat([filtered_df['primero'], filtered_df['segundo'], filtered_df['tercero']])
        counts = all_numbers.value_counts()
       
        calientes = counts.head(top_n).index.astype(int).tolist()
        frios = counts.tail(top_n).index.astype(int).tolist()
        return calientes, frios

    def validate_filters(self, n1, n2, sum_min, sum_max):
        # Filtro estricto de dispersión por decenas
        decenas_ok = (n1 // 10 != n2 // 10)
        # Filtro de sumatoria gaussiana controlada
        sum_ok = (sum_min <= (n1 + n2) <= sum_max)
        return decenas_ok and sum_ok

    def generate_super_pale(self, pool_tarde, pool_noche, sum_min, sum_max, max_combinations=4):
        combinations = []
        for n_tarde in pool_tarde:
            for n_noche in pool_noche:
                if self.validate_filters(n_tarde, n_noche, sum_min, sum_max):
                    combinations.append((f"{n_tarde:02d}", f"{n_noche:02d}"))
                if len(combinations) >= max_combinations:
                    break
        return combinations
# =====================================================================# 🗄️ CAPA 2: INTEGRACIÓN CLOUD GOOGLE SHEETS# =====================================================================SHEET_NAME = "LotoMetrika_Historial"SCOPE = ["https://google.com", "https://googleapis.com"]
def conectar_google_sheets():
    try:
        json_credentials = st.secrets["google"]["credentials"]
        creds_dict = json.loads(json_credentials)
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, SCOPE)
        client = gspread.authorize(creds)
        sheet = client.open(SHEET_NAME).sheet1
        return sheet
    except Exception:
        return None
def cargar_historial(sheet):
    if not sheet:
        return pd.DataFrame(columns=["fecha", "corredor", "jugada", "monto", "nota"])
    try:
        data = sheet.get_all_records()
        if not data:
            return pd.DataFrame(columns=["fecha", "corredor", "jugada", "monto", "nota"])
        return pd.DataFrame(data)
    except Exception:
        return pd.DataFrame(columns=["fecha", "corredor", "jugada", "monto", "nota"])
def guardar_simulacion(sheet, fecha, corredor, jugada, monto, nota):
    if not sheet:
        return False
    try:
        sheet.append_row([fecha, corredor, jugada, int(monto), nota])
        return True
    except Exception:
        return False
def limpiar_historial(sheet):
    if not sheet:
        return False
    try:
        all_rows = sheet.get_all_values()
        if len(all_rows) > 1:
            sheet.delete_rows(2, len(all_rows))
        return True
    except Exception:
        return False
# =====================================================================# 🖥️ CAPA 3: INTERFAZ MÓVIL (Streamlit UI)# =====================================================================
st.set_page_config(page_title="LotoMetrika RD", page_icon="📊", layout="centered")
# Inicialización de subsistemassheet = conectar_google_sheets()core = LotoMetrikaCore()
# Títulos de pantalla optimizados para smartphones
st.markdown("<h2 style='text-align: center; color: #1E88E5;'>📊 LotoMetrika RD</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center;'><b>Súper Palé Optimizer v2.2 (Single-File Cloud Deploy)</b></p>", unsafe_allow_html=True)
if not sheet:
    st.warning("⚠️ **Modo Local Activo.** Agrega tus credenciales en los Secrets de Streamlit Cloud para desbloquear la sincronización permanente de Google Sheets.")
# --- BARRA LATERAL (SIDEBAR) CONTROLES TÁCTILES ---
st.sidebar.header("⚙️ Ajustes de Filtros")combinacion_loterias = st.sidebar.selectbox(
    "Corredor Dominicano Activo:",
    ["NACIONAL (Gana Más + Nacional Noche)", "REAL (Real Tarde + Loteka Noche)"]
)

st.sidebar.subheader("📉 Rango de la Suma (Gauss)")sum_min = st.sidebar.slider("Suma Mínima:", min_value=10, max_value=80, value=30, step=5)sum_max = st.sidebar.slider("Suma Máxima:", min_value=90, max_value=190, value=150, step=5)
# Capital fijo determinado para prácticas reales de juego sugerido por el usuariopresupuesto = 100
st.sidebar.metric(label="Presupuesto Práctica Fijo", value=f"RD$ {presupuesto}")
# --- SECCIÓN CENTRAL: CÁLCULOS ---
st.subheader("🎯 Combinaciones Recomendadas")
if "NACIONAL" in combinacion_loterias:
    pool_tarde, _ = core.get_frequencies("NACIONAL", "TARDE")
    pool_noche, _ = core.get_frequencies("NACIONAL", "NOCHE")else:
    pool_tarde, _ = core.get_frequencies("REAL", "TARDE")
    pool_noche, _ = core.get_frequencies("LOTEKA", "NOCHE")
pales_sugeridos = core.generate_super_pale(pool_tarde, pool_noche, sum_min, sum_max)
if pales_sugeridos:
    monto_unidad = max(5, int(presupuesto / len(pales_sugeridos)))
  
    for idx, pale in enumerate(pales_sugeridos, 1):
        st.markdown(
            f"""
            <div style='background-color: #E3F2FD; padding: 20px; border-radius: 12px; margin-bottom: 12px; border-left: 6px solid #1E88E5;'>
                <b style='color: #0D47A1; font-size: 14px;'>SÚPER PALÉ #{idx}:</b>
                <span style='font-size: 24px; font-weight: bold; margin-left: 15px; color: #1565C0;'>{pale[0]} ➔ {pale[1]}</span>
            </div>
            """,
            unsafe_allow_html=True
        )
  
    st.info(f"💰 **Distribución Sugerida:** Coloca **RD$ {monto_unidad}** a cada combinación en la banca.")
   
    # --- FORMULARIO DE REGISTRO EN GOOGLE SHEETS ---
    st.markdown("---")
    st.subheader("📝 Bitácora de Registro Práctico")
   
    with st.form("registro_practica"):
        st.write("Registrar simulación en el libro histórico:")
        pale_seleccionado = st.selectbox("Selecciona combinación:", [f"{p[0]} ➔ {p[1]}" for p in pales_sugeridos])
        observacion = st.text_input("Nota o Comentario (Opcional):", placeholder="Ej: Simulación del martes")
       
        submit_btn = st.form_submit_button("💾 Guardar en Google Sheets")
       
        if submit_btn:
            if sheet:
                fecha_str = datetime.date.today().strftime("%Y-%m-%d")
                corredor_clean = "NACIONAL" if "NACIONAL" in combinacion_loterias else "REAL/LOTEKA"
                exito = guardar_simulacion(sheet, fecha_str, corredor_clean, pale_seleccionado, monto_unidad, observacion if observacion else "Sin notas")
                if exito:
                    st.success("✅ Datos sincronizados correctamente en la nube.")
                else:
                    st.error("❌ Fallo en permisos de escritura del Google Sheet.")
            else:
                st.error("❌ Función deshabilitada. Conexión Cloud inactiva.")else:
    st.warning("⚠️ Ajusta los deslizadores laterales. Los filtros actuales son muy estrictos para la distribución histórica.")
# --- HISTORIAL DESDE LA NUBE ---
st.markdown("---")
st.subheader("🗄️ Historial del Libro Central (Cloud)")
if sheet:
    df_historial = cargar_historial(sheet)
    if not df_historial.empty:
        for _, row in df_historial.iloc[::-1].iterrows():
            st.markdown(
                f"""
                <div style='background-color: #F5F5F5; padding: 12px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #757575;'>
                    <small style='color: #616161;'>{row['fecha']} | {row['corredor']}</small><br>

Jugada: {row['jugada']} | Monto: RD$ {row['monto']}

Nota: {row['nota']}

""",
unsafe_allow_html=True
)
if st.button("🗑️ Borrar Historial de la Nube"):
if limpiar_historial(sheet):
st.success("Historial vaciado con éxito.")
else:
st.caption("No existen registros previos almacenados en la hoja de cálculo.")
else:
st.caption("Inserta tus llaves criptográficas de Google en los Secrets de la plataforma para ver el historial.")


---
