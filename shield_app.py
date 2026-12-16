import streamlit as st
import pandas as pd
import numpy as np
from satellite_ogs_engine import PhotonicsShieldEngine

st.set_page_config(
    page_title="PhotonicsShield™ Space-to-Ground Quantum Security",
    page_icon="🛰️",
    layout="wide"
)

if "shield_auth" not in st.session_state:
    st.session_state.shield_auth = False

if not st.session_state.shield_auth:
    st.markdown("## 🛡️ PhotonicsShield™ Enterprise Portal")
    st.info("แพลตฟอร์มจำลองการสื่อสารควอนตัมผ่านดาวเทียม (Satellite QKD) และระบบความปลอดภัย Data Center ยุคหลังควอนตัม")
    key_input = st.text_input("Enterprise Access Key", type="password", placeholder="••••••••••")
    if st.button("เข้าสู่ระบบ (Login)", type="primary"):
        if key_input == "quantum2026":
            st.session_state.shield_auth = True
            st.rerun()
        else:
            st.error("❌ รหัสผ่านไม่ถูกต้อง")
    st.stop()

with st.sidebar:
    st.header("🔭 Optical Ground Station (OGS)")
    station_preset = st.selectbox(
        "เลือกสถานีภาคพื้นดินในประเทศไทย",
        [
            "Chiang Mai OGS — Doi Inthanon (2.4m Telescope)",
            "Chiang Mai OGS — Mae Rim Sirindhorn Park (0.7m Telescope)",
            "Sriracha Space Teleport — Chonburi (1.0m OGS)",
            "Songkhla Regional Observatory (0.7m Telescope)"
        ]
    )

    if "2.4m" in station_preset:
        default_d = 2.4
    elif "1.0m" in station_preset:
        default_d = 1.0
    else:
        default_d = 0.7

    telescope_d = st.slider("ขนาดหน้ากล้องโทรทรรศน์ (เมตร)", 0.4, 3.0, default_d, step=0.1)
    sat_altitude = st.slider("ความสูงวงโคจรดาวเทียม LEO (กม.)", 400.0, 1200.0, 550.0, step=50.0)
    wavelength = st.selectbox("ความยาวคลื่นเลเซอร์ควอนตัม (nm)", [810.0, 850.0, 1550.0], index=0)

    st.divider()
    st.markdown("""
    **Ecosystem Integration:**
    - 🛰️ **Space Segment:** Decoy-State BB84
    - 🔭 **Ground Segment:** Adaptive Optics (EvWaCo)
    - 🏢 **Data Center:** PQC + QKD Key Pool
    - 🧬 **Anchor App:** PhotonicsCure™ Pharma Data
    """)
    if st.button("ออกจากระบบ (Logout)"):
        st.session_state.shield_auth = False
        st.rerun()

engine = PhotonicsShieldEngine(
    station_name=station_preset,
    telescope_diameter_m=telescope_d,
    altitude_km=sat_altitude,
    wavelength_nm=wavelength
)

st.title("🛰️ PhotonicsShield™ Space-to-Ground Quantum-Safe Orchestrator")
st.caption("Full 7-Lab Suite: Satellite QKD, Fiber Relay, Intrusion Detection & Enterprise ROI")

tabs = st.tabs([
    "📡 1. Link Budget",
    "🌍 2. Orbital Pass",
    "🔭 3. Adaptive Optics",
    "🔐 4. PQC & N8N Audit",
    "🌐 5. Space-to-Fiber Relay",
    "🕵️ 6. Eavesdrop Detector",
    "💼 7. Enterprise ROI"
])

with tabs[0]:
    st.subheader("📡 Satellite-to-Ground Quantum Link Budget Analyzer")
    c1, c2, c3 = st.columns(3)
    el_deg = c1.slider("มุมเงยของดาวเทียมเหนือขอบฟ้า (°)", 15.0, 90.0, 60.0, step=5.0)
    weather_cond = c2.selectbox("สภาพชั้นบรรยากาศเหนือสถานี", ["Clear (ท้องฟ้าโปร่ง)", "Hazy / PM2.5 (ฝุ่นละออง)", "Thin Cloud (เมฆบาง)"])
    ao_enabled = c3.toggle("เปิดใช้งาน Adaptive Optics / Wavefront Sensing", value=True)

    if st.button("คำนวณ Link Budget และอัตราการสร้างคีย์", type="primary"):
        res = engine.simulate_single_point(elevation_deg=el_deg, weather=weather_cond, adaptive_optics=ao_enabled)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("ระยะทางแนวเฉียง", f"{res['slant_range_km']} km", f"Spot Ø {res['spot_diameter_m']} m")
        m2.metric("Channel Loss รวม", f"{res['total_loss_dB']} dB")
        m3.metric("QBER", f"{res['qber_pct']}%", "เกณฑ์ปลอดภัย < 11%")
        m4.metric("Secure Key Rate", f"{res['secure_key_rate_kbps']} kbps", f"{res['aes256_keys_per_sec']} AES-256 keys/s")

with tabs[1]:
    st.subheader("🌍 Full LEO Satellite Pass Trajectory & Key Pool Harvest")
    p1, p2, p3 = st.columns(3)
    max_el = p1.slider("มุมเงยสูงสุดของรอบโคจร (°)", 30.0, 90.0, 75.0, step=5.0)
    duration_s = p2.slider("ระยะเวลาที่ผ่านเหนือสถานี (วินาที)", 240, 720, 480, step=60)
    pass_weather = p3.selectbox("สภาพอากาศระหว่างโคจรผ่าน", ["Clear (ท้องฟ้าโปร่ง)", "Hazy / PM2.5 (ฝุ่นละออง)", "Thin Cloud (เมฆบาง)"], key="pass_w")

    if st.button("จำลองรอบการโคจรเต็มรูปแบบ", type="primary"):
        pass_res = engine.simulate_full_orbital_pass(max_elevation_deg=max_el, pass_duration_sec=duration_s, weather=pass_weather, adaptive_optics=True)
        st.session_state["last_peak_kbps"] = pass_res["peak_key_rate_kbps"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("ปริมาณคีย์รวมต่อ 1 Pass", f"{pass_res['total_secure_kbits']} kbits", f"{pass_res['total_secure_KB']} KB")
        k2.metric("จำนวนกุญแจ AES-256 ที่ได้", f"{pass_res['total_aes256_keys_generated']:,} Keys")
        k3.metric("ความเร็วสูงสุด", f"{pass_res['peak_key_rate_kbps']} kbps")
        k4.metric("QBER ต่ำสุด", f"{pass_res['min_qber_pct']}%")
        df_traj = pass_res["trajectory_df"]
        st.line_chart(df_traj.set_index("time_sec")[["secure_key_rate_kbps"]], use_container_width=True)

with tabs[2]:
    st.subheader("🔭 Adaptive Optics (Wavefront Sensing) Impact Comparison")
    comp_weather = st.selectbox("เลือกสภาวะความปั่นป่วนของชั้นบรรยากาศ", ["Clear (ท้องฟ้าโปร่ง)", "Hazy / PM2.5 (ฝุ่นละออง)", "Thin Cloud (เมฆบาง)"], index=1)
    angles = [20, 30, 45, 60, 75, 90]
    comp_rows = []
    for ang in angles:
        r_on = engine.simulate_single_point(ang, weather=comp_weather, adaptive_optics=True)
        r_off = engine.simulate_single_point(ang, weather=comp_weather, adaptive_optics=False)
        comp_rows.append({
            "Elevation (°)": ang,
            "Key Rate WITH Adaptive Optics (kbps)": r_on["secure_key_rate_kbps"],
            "Key Rate WITHOUT Adaptive Optics (kbps)": r_off["secure_key_rate_kbps"],
            "QBER WITH AO (%)": r_on["qber_pct"],
            "QBER WITHOUT AO (%)": r_off["qber_pct"]
        })
    df_comp = pd.DataFrame(comp_rows)
    st.bar_chart(df_comp.set_index("Elevation (°)")[["Key Rate WITH Adaptive Optics (kbps)", "Key Rate WITHOUT Adaptive Optics (kbps)"]], use_container_width=True)
    st.dataframe(df_comp, use_container_width=True)

with tabs[3]:
    st.subheader("🔐 Data Center Cryptographic Discovery & N8N Automation Hook")
    default_assets = [
        {"name": "PhotonicsCure-DrugFormula-Vault", "domain": "Pharma R&D (IP)", "encryption": "RSA-2048", "data_shelf_life_years": 20},
        {"name": "Hospital-Genomic-Database-TH", "domain": "Healthcare / Precision Rx", "encryption": "ECDSA-P256", "data_shelf_life_years": 50},
        {"name": "Core-Banking-SWIFT-Gateway", "domain": "Financial Settlement", "encryption": "RSA-4096", "data_shelf_life_years": 15},
        {"name": "Telco-QKD-KMS-Tunnel-01", "domain": "Quantum-Safe Backbone", "encryption": "ML-KEM-768 + QKD", "data_shelf_life_years": 30}
    ]
    qkd_pool = st.session_state.get("last_peak_kbps", 48.5)
    if st.button("สแกนความเสี่ยงควอนตัมและสร้าง N8N Alert Payload", type="primary"):
        audit = engine.scan_datacenter_pqc_readiness(default_assets, qkd_available_kbps=qkd_pool)
        st.warning(f"⚠️ พบสินทรัพย์ที่มีความเสี่ยงระดับวิกฤต (Critical HNDL Threat) จำนวน **{audit['critical_count']} รายการ**")
        st.dataframe(audit["audit_df"], use_container_width=True)
        with st.expander("🔌 ดู JSON Payload สำหรับส่งเข้า N8N Automated Cyber Security Workflow"):
            st.json(audit["n8n_webhook_payload"])

with tabs[4]:
    st.subheader("🌐 Hybrid Space-to-Fiber Quantum Relay (OGS to Data Center)")
    st.write("จำลองการส่งต่อกุญแจควอนตัมจากสถานีรับสัญญาณดาวเทียมภาคพื้นดิน ผ่านเครือข่ายสายใยแก้วนำแสงของ Telco ไปยัง Data Center")
    f1, f2, f3 = st.columns(3)
    sat_in_kbps = f1.number_input("อัตราคีย์ที่รับได้จากดาวเทียม (kbps)", 5.0, 500.0, float(st.session_state.get("last_peak_kbps", 48.5)))
    fiber_dist = f2.slider("ระยะทางสายไฟเบอร์จาก OGS ถึง Data Center (กม.)", 5.0, 200.0, 80.0, step=5.0)
    use_relay = f3.toggle("เปิดใช้ Trusted KMS Relay ทุก 40 กม.", value=True)

    if st.button("คำนวณประสิทธิภาพท่อส่ง Space-to-Fiber", type="primary"):
        hyb = engine.simulate_space_to_fiber_hybrid(sat_key_rate_kbps=sat_in_kbps, fiber_distance_km=fiber_dist, use_trusted_relay=use_relay)
        h1, h2, h3 = st.columns(3)
        h1.metric("สถาปัตยกรรมโครงข่าย", hyb["architecture"])
        h2.metric("อัตราคีย์ที่ส่งถึง Data Center", f"{hyb['delivered_key_rate_kbps']} kbps")
        h3.metric("ความสามารถรีเฟรชกุญแจ AES-256", f"{hyb['aes256_refresh_capacity']} Keys/sec")

with tabs[5]:
    st.subheader("🕵️ Quantum Eavesdropping & Decoy-State Intrusion Detector")
    st.write("ทดสอบการตรวจจับแฮกเกอร์ (Eve) ที่พยายามดักฟังโฟตอนระหว่างการส่งสัญญาณ")
    eve_pct = st.slider("สัดส่วนการแอบดักวัดสัญญาณของแฮกเกอร์ (% Intercept)", 0, 100, 0, step=5)
    atk = engine.simulate_eavesdropping_attack(intercept_ratio_pct=eve_pct)

    a1, a2, a3 = st.columns(3)
    a1.metric("ค่า QBER ที่ตรวจวัดได้", f"{atk['measured_qber_pct']}%", "เกณฑ์เตือนภัย > 11%")
    a2.metric("อัตราส่วน Decoy / Signal Yield", f"{atk['decoy_to_signal_ratio']}", "ปกติ > 0.85")
    a3.metric("สถานะความปลอดภัยช่องสัญญาณ", "COMPROMISED" if atk["is_compromised"] else "SECURE")

    if atk["is_compromised"]:
        st.error(atk["security_status"])
    else:
        st.success(atk["security_status"])

with tabs[6]:
    st.subheader("💼 Enterprise ROI & HNDL Risk Calculator (สำหรับ Telco & Data Center)")
    st.write("ประเมินความคุ้มค่าทางการเงินของการลงทุนระบบ Quantum-Safe Cloud เทียบกับความเสี่ยงข้อมูลความลับรั่วไหล")
    r1, r2, r3 = st.columns(3)
    breach_val = r1.number_input("มูลค่าความเสียหายหากข้อมูลความลับรั่วไหล (ล้านบาท)", 10.0, 2000.0, 250.0, step=10.0)
    hndl_prob = r2.slider("โอกาสเกิดภัยคุกคาม HNDL ใน 5 ปีข้างหน้า (%)", 5, 80, 30, step=5)
    sub_cost = r3.number_input("ค่าเช่าใช้บริการ Quantum-Safe Cloud ต่อปี (ล้านบาท)", 0.5, 50.0, 2.4, step=0.2)

    roi = engine.calculate_enterprise_roi(breach_cost_million_thb=breach_val, hndl_probability_pct=hndl_prob, annual_qkd_subscription_thb=sub_cost)
    m_roi1, m_roi2, m_roi3 = st.columns(3)
    m_roi1.metric("มูลค่าความเสี่ยงที่คาดว่าจะสูญเสีย/ปี", f"{roi['expected_annual_risk_m_thb']} ล้านบาท")
    m_roi2.metric("มูลค่าความเสี่ยงสุทธิที่ป้องกันได้", f"{roi['net_value_protected_m_thb']} ล้านบาท")
    m_roi3.metric("ผลตอบแทนการป้องกันความเสี่ยง (ROI)", roi["roi_multiple"])
