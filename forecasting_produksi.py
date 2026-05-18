import streamlit as st
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
import base64

# ========================
# LOAD MODEL
# ========================
@st.cache_resource
def load_model():
    try:
        svm = joblib.load("model_svm.pkl")
        return {"svm": svm, "mode": "real"}
    except Exception as e:
        st.error(f"Gagal load model: {e}")
        st.stop()

# ========================
# PREDIKSI
# ========================
def predict_svm(po, plan, bahan, jam, lag1, lag2, models):
    X = pd.DataFrame([[po, plan, bahan, jam, lag1, lag2]],
                     columns=["po", "plan", "bahan", "jam kerja", "lag1", "lag2"])

    if models.get("mode") == "real":
        pred = models["svm"].predict(X)[0]
    else:
        st.error("Model tidak tersedia. Silakan cek file model.")
        st.stop()

    return max(0, round(pred, 2))

# ========================
# ERROR
# ========================
def hitung_error(aktual, pred):
    error = aktual - pred
    ae = abs(error)
    ape = (ae / aktual * 100) if aktual != 0 else 0
    return error, ae, ape

# ========================
# CONFIG
# ========================
st.set_page_config(page_title="Forecasting Produksi", layout="centered")

# ========================
# HEADER
# ========================
def get_base64(file):
    with open(file, "rb") as f:
        return base64.b64encode(f.read()).decode()

logo = get_base64("logo.png")

st.markdown(f"""
<div style="display:flex; align-items:center; gap:15px;">
    <img src="data:image/png;base64,{logo}" style="height:80px;">
    <div>
        <h2 style="margin:0;">Forecasting Produksi</h2>
        <p style="margin:0; color:gray;">
        Teknik Industri - Universitas Bhayangkara Jakarta Raya
        </p>
    </div>
</div>
""", unsafe_allow_html=True)

models = load_model()

# ========================
# SESSION
# ========================
if "history" not in st.session_state:
    st.session_state.history = []

if "last_pred" not in st.session_state:
    st.session_state.last_pred = None

# ========================
# INPUT
# ========================
st.subheader("Input Data Produksi")

col1, col2 = st.columns(2)

with col1:
    po = st.number_input("PO (kg)", value=4000)
    bahan = st.number_input("Bahan (kg)", value=5200)
    lag1 = st.number_input("Hasil Hari Sebelumnya (lag1)", value=4500)

with col2:
    plan = st.number_input("Plan (kg)", value=5000)
    jam = st.number_input("Jam Kerja", value=250)
    lag2 = st.number_input("Hasil 2 Hari Sebelumnya (lag2)", value=4300)

# ========================
# PREDIKSI
# ========================
if st.button("Prediksi"):

    # ✅ VALIDASI DULU
    if min(po, plan, bahan, jam, lag1, lag2) <= 0:
        st.error("Semua input harus bernilai positif")
        st.stop()

    # ✅ BARU PREDIKSI
    pred_svm = predict_svm(po, plan, bahan, jam, lag1, lag2, models)

    st.session_state.last_pred = pred_svm

    st.session_state.history.append({
        "Waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "PO": po,
        "Plan": plan,
        "Bahan": bahan,
        "Jam Kerja": jam,
        "Prediksi SVM (kg)": pred_svm
    })

# ========================
# HASIL
# ========================
if st.session_state.last_pred is not None:
    st.subheader("Hasil Prediksi")
    st.success(f"Hasil Prediksi SVM: {st.session_state.last_pred} kg")

    # evaluasi
    st.subheader("Evaluasi (Opsional)")
    aktual = st.number_input("Nilai Aktual", value=0)

    if aktual > 0:
        error, ae, ape = hitung_error(aktual, st.session_state.last_pred)

        st.write(f"Error: {error:.2f}")
        st.write(f"AE: {ae:.2f}")
        st.write(f"APE: {ape:.2f} %")
    else:
        st.info("Masukkan nilai aktual untuk melihat evaluasi error")
    # ========================
    # EVALUASI PRODUKSI
    # ========================
    st.subheader("Evaluasi Produksi")

    # terhadap PO
    selisih_po = aktual - po
    if selisih_po > 0:
        st.error("Overproduction terhadap PO (produksi melebihi permintaan)")
    elif selisih_po < 0:
        st.warning("Underproduction terhadap PO (produksi kurang dari permintaan)")
    else:
        st.success("Produksi sesuai PO")

    # terhadap Plan
    selisih_plan = aktual - plan
    if selisih_plan > 0:
        st.error("Overproduction terhadap Plan (produksi melebihi rencana)")
    elif selisih_plan < 0:
        st.warning("Underproduction terhadap Plan (produksi kurang dari rencana)")
    else:
        st.success("Produksi sesuai Plan")
        
        
# ========================
# RIWAYAT
# ========================
st.subheader("📜 Riwayat Prediksi")

import io

if st.session_state.history:
    df_history = pd.DataFrame(st.session_state.history)
    st.dataframe(df_history, use_container_width=True)

    # ========================
    # DOWNLOAD EXCEL
    # ========================
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df_history.to_excel(writer, index=False, sheet_name='Riwayat Prediksi')

    st.download_button( 
        label="⬇️ Download Excel",
        data=buffer.getvalue(),
        file_name="riwayat_prediksi.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    if st.button("Hapus Riwayat"):
        st.session_state.history = []
        st.session_state.last_pred = None